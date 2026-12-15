# Software Rasterizer Pipeline

The pipeline a GPU implements in hardware, written by hand:

```text
 vertices (model space)
    │  model matrix
 world space
    │  view matrix (lookAt)
 view space                      ← backface cull / lighting is cheapest here
    │  projection matrix
 clip space (homogeneous, w = distance in front of eye)
    │  clip against near plane (and the frustum sides)
    │  perspective divide → NDC
 NDC
    │  viewport transform (scale, translate, flip y)
 screen space
    │  triangle setup: bounding box, edge functions
 fragments
    │  depth test → interpolate attributes → shade → write
 framebuffer → PPM
```

## 1. Framebuffer

Two buffers of `width * height`:

- color: three floats per pixel, linear space, `0.0–1.0`
- depth: one float per pixel, initialized to `-inf` when storing `1/w` (or `+inf` when
  storing NDC `z` with a "keep smaller" test)

Choose one convention and never mix it. Mixing is the most common cause of objects drawing
in reverse depth order.

A third buffer counting writes per pixel is worth the memory during development: it detects
double-shading on shared edges and gaps between triangles, neither of which is visible in
the final image.

## 2. Vertex processing

Per vertex: transform to clip space, keep the world-space position and normal for shading,
and store `1/clip.w`.

```python
def process_vertex(v, model, view, proj):
    world = model @ v.pos4
    viewp = view @ world
    clip  = proj @ viewp
    return Vertex(
        clip   = clip,
        inv_w  = 1.0 / clip.w,          # guard w <= 0 by clipping first
        world  = world.xyz,
        normal = (normal_matrix @ v.normal).normalized(),
        uv     = v.uv,
    )
```

Backface culling can be done here in view space with the projected area sign, or after
projection with the screen-space signed area. Culling before the divide avoids work for
invisible triangles, but only culling in screen space respects the winding exactly as the
rasterizer sees it. For a learning renderer, cull in screen space right after the viewport
transform — the sign is unambiguous and easy to verify.

## 3. Clipping

Never rasterize a triangle with any vertex at `w <= 0`: the divide flips its coordinates to
the far side of the screen and produces long sliver artifacts across the image.

Clip the triangle in homogeneous clip space against `w >= epsilon` (the near plane), and
optionally against the four side planes. Sutherland–Hodgman handles a convex polygon:

```python
def clip_near(poly):
    out = []
    for i, cur in enumerate(poly):
        prev = poly[i - 1]
        cur_in  = cur.clip.w >= EPS
        prev_in = prev.clip.w >= EPS
        if cur_in != prev_in:
            t = (EPS - prev.clip.w) / (cur.clip.w - prev.clip.w)
            out.append(lerp_vertex(prev, cur, t))
        if cur_in:
            out.append(cur)
    return out          # fan-triangulate the result: (0, i, i+1)
```

Clipping a triangle yields 3 or 4 vertices; re-triangulate as a fan. Skipping near-plane
clipping is acceptable only while the camera stays outside the scene — the moment it enters
geometry, the renderer breaks, and the bug looks like a rasterizer bug rather than a
missing stage.

## 4. Triangle setup and fill

```python
def rasterize(v0, v1, v2, fb):
    # screen positions already computed
    area = edge(v0.s, v1.s, v2.s)
    if abs(area) < 1e-9:            # degenerate
        return
    if CULL and area > 0:           # back-facing once y is flipped; verify the sign once
        return

    minx = max(0, floor(min(v0.s.x, v1.s.x, v2.s.x)))
    maxx = min(fb.w - 1, ceil(max(v0.s.x, v1.s.x, v2.s.x)))
    # same for y

    for py in range(miny, maxy + 1):
        for px in range(minx, maxx + 1):
            p = Vec2(px + 0.5, py + 0.5)          # pixel center
            w0 = edge(v1.s, v2.s, p) / area
            w1 = edge(v2.s, v0.s, p) / area
            w2 = edge(v0.s, v1.s, p) / area
            if w0 < 0 or w1 < 0 or w2 < 0:
                continue                           # cull handles winding, so all >= 0

            inv_w = w0*v0.inv_w + w1*v1.inv_w + w2*v2.inv_w
            if inv_w <= fb.depth[py][px]:
                continue                           # farther than what is already there
            fb.depth[py][px] = inv_w

            world  = persp_lerp(v0.world,  v1.world,  v2.world,  w0, w1, w2)
            normal = persp_lerp(v0.normal, v1.normal, v2.normal, w0, w1, w2).normalized()
            fb.color[py][px] = shade(world, normal, view_dir)
```

Notes that matter:

- Test edges against pixel **centers** (`px + 0.5`). Testing integer corners shifts every
  triangle by half a pixel and creates one-pixel cracks between adjacent triangles.
- With back-facing triangles culled, all three weights are non-negative for inside points.
  If both windings are allowed instead, test `(all >= 0) or (all <= 0)`.
- Adjacent triangles sharing an edge can both claim an edge pixel (double shading) or
  neither (a gap). With opaque shading the depth test hides it; with blending it does not.
  Apply a top-left fill rule: accept a pixel exactly on an edge only if that edge is a
  top or left edge.
- Reject the fragment **before** interpolating attributes when the depth test fails. Cheap
  early-out, large speedup.

Incremental edge stepping — computing `edge` once per row and adding a constant per
column — turns this into a real-time-ish rasterizer, but only do it after correctness is
established. Naive per-pixel edge functions are far easier to debug.

## 5. Shading

Ordered by cost and by how much they teach:

**Flat** — one normal per triangle, constant color. Fastest way to confirm geometry,
culling, and depth are right.

**Gouraud** — interpolate the shaded color at the three vertices. Smooth, but specular
highlights are lost because highlights are not linear in the interpolated quantities.

**Blinn-Phong per fragment** — the default target:

```text
L = normalize(light_dir * -1)             # toward the light
N = normalize(normal)
V = normalize(eye - world)
H = normalize(L + V)

diffuse  = max(0, dot(N, L)) * albedo * light_color
specular = max(0, dot(N, H))**shininess * spec_color
color   = ambient + diffuse + specular
```

Use `dot(N, H)` (Blinn) rather than `dot(reflect(-L, N), V)` (Phong): it is cheaper and does
not cut off at grazing angles.

Shade in world space with world-space normals. Shading in view space also works and is
slightly cheaper, but then `V` is constant `(0, 0, 1)` and the light must be transformed too.

## 6. Textures

Sample with `u, v` in `[0, 1]`, `v` flipped relative to image rows:

```python
tx = int(u * (tex.w - 1) + 0.5)
ty = int((1 - v) * (tex.h - 1) + 0.5)
```

Interpolate `u` and `v` with the perspective-correct formula from `math-primer.md`, then
apply the same `/w` correction to the sampled result. Nearest-neighbor sampling is fine
initially; bilinear is a small, satisfying upgrade.

Mipmaps are only worth adding once the scene has distant, high-frequency textures — the
aliasing is obvious as shimmering. Generate the chain by averaging 2×2 blocks and choose
the level from the screen-space derivative of `u` (or from `log2` of the texture footprint).

## 7. Output

PPM `P6` is the least-effort correct format:

```python
def write_ppm(path, w, h, pixels):          # pixels: list of (r, g, b) floats, linear
    with open(path, "wb") as f:
        f.write(f"P6\n{w} {h}\n255\n".encode())
        for c in pixels:
            f.write(bytes(to_srgb_byte(v) for v in c))
```

Encode sRGB on the way out and clamp to `[0, 255]`. A `P6` file needs no library to write
and opens in every image viewer; `scripts/check_render.py` can validate it and export PNG.

## 8. Anti-aliasing

Supersample: render at `2×` or `4×` resolution and box-filter down, or take N jittered
samples per pixel. Supersampling by resolution is a two-line change and usually enough.
Note that it does not fix aliasing inside textures — that is mipmapping's job.

## 9. Performance, once it is correct

- Move to integer edge stepping; avoid floats in the inner loop where possible.
- Skip the depth write for fragments that fail early.
- Cull backfaces before the divide.
- Process triangles in parallel over scanlines if the language allows it safely.
- A pure-Python rasterizer at 800×600 with a few hundred triangles takes seconds, not
  milliseconds. That is acceptable; optimize only if it blocks iteration.

## 10. Debugging order

When the image is wrong, check in this sequence — each step rules out everything after it:

1. **Clip-space `w`** for a known vertex. If `w <= 0`, fix clipping.
2. **NDC** for that vertex. If outside `[-1, 1]`, the projection or camera is wrong.
3. **Screen coordinates**. If mirrored or flipped, the viewport transform is wrong.
4. **Winding sign** on a known front-facing triangle.
5. **Depth values** at one pixel. If they decrease with distance, the convention is
   inverted.
6. **Normals** drawn as RGB. `(0.5 + 0.5n)` per channel should look like a smooth, mostly
   pastel surface.
7. **Interpolation** on a checkerboard floor at a grazing angle. Bent lines mean missing
   perspective correction.
