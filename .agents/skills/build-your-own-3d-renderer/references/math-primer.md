# Math Primer for a From-Scratch Renderer

Only what a renderer actually needs, with the derivations that tutorials usually skip and
numeric self-tests that catch sign and layout errors immediately.

## Conventions

Fix these before writing code and record them in the project README:

- **Right-handed** world space, `+x` right, `+y` up, `+z` toward the viewer.
- **Camera looks down `-z`** in view space (OpenGL style). View space is therefore
  "in front of the camera = negative `z`".
- **Column vectors**, `v' = M · v`. Matrices stored **row-major** as `m[r * 4 + c]`, so a
  matrix-vector product is `out[r] = Σc m[r * 4 + c] * v[c]`.
- **Depth range `[-1, 1]`** after projection.
- **Counter-clockwise** triangles are front-facing.

Changing any of these is fine; changing them mid-project is not. Two sign errors in
different stages cancel out and produce a plausible but wrong image.

## Vectors

```text
dot(a, b)   = ax*bx + ay*by + az*bz
cross(a, b) = (ay*bz - az*by, az*bx - ax*bz, ax*by - ay*bx)
len(a)      = sqrt(dot(a, a))
normalize(a)= a / len(a)          # guard len(a) == 0
```

Useful facts:

- `dot(a, b) = |a||b|cos θ`. Negative dot between a surface normal and a light direction
  means the surface faces away from the light.
- `cross(a, b)` is perpendicular to both, following the right-hand rule. Its magnitude is
  twice the triangle area — which is why the cross product doubles as a rasterizer's area
  and facing test.
- `reflect(d, n) = d - 2 * dot(d, n) * n` for a unit `n`.
- Snell's law with `η = n1 / n2`:
  `cosi = -dot(d, n)`, `k = 1 - η²(1 - cosi²)`; if `k < 0` the ray is totally internally
  reflected, else
  `t = η*d + (η*cosi - sqrt(k))*n`.

## Matrices

A 4×4 matrix holds an affine transform: a 3×3 linear part (rotation, scale, shear) plus a
translation column.

```text
        | r00 r01 r02 tx |
   M =  | r10 r11 r12 ty |
        | r20 r21 r22 tz |
        |  0   0   0  1  |
```

Composition is ordered and non-commutative. To rotate a model, then place it in the world,
then view it, then project:

```text
clip = P · V · M · v_local
```

Read right to left: model first, then view, then projection. If the image is wrong, this
ordering is the first thing to check — many tutorials store matrices transposed, which
flips the order of multiplication.

**Normals do not transform like points.** Translation must not apply, and non-uniform
scale must not distort them. Transform normals by the inverse transpose of the upper 3×3
of the model matrix, then renormalize. For rigid transforms the rotation part alone
suffices.

## Homogeneous coordinates and the divide

A point is `(x, y, z, 1)`; a direction is `(x, y, z, 0)` so translation leaves it alone.
Projection writes a non-1 `w`, and the perspective divide converts back:

```text
clip  = P · V · M · (x, y, z, 1)     # clip.w = distance in front of the camera
ndc   = clip.xyz / clip.w            # the divide
```

`w <= 0` means the vertex is at or behind the eye plane. Such vertices must be clipped,
not rendered — this is the source of the "geometry explodes when the camera moves inside
the model" bug.

## `lookAt` — building the view matrix

Given `eye`, `target`, `up`:

```text
f = normalize(target - eye)      # forward
s = normalize(cross(f, up))      # right
u = cross(s, f)                  # true up, orthogonalized

V = |  s.x  s.y  s.z  -dot(s, eye) |
    |  u.x  u.y  u.z  -dot(u, eye) |
    | -f.x -f.y -f.z   dot(f, eye) |
    |   0    0    0         1      |
```

`V` maps the eye to the origin and `target` onto `-z`, which is why the third row is `-f`.

*Self-test:* with `eye = (0, 0, 5)`, `target = (0, 0, 0)`, `up = (0, 1, 0)`,
`V · (0, 0, 0, 1)` must be `(0, 0, -5, 1)`.

Degenerate case: if `up` is parallel to `f` (camera looking straight up or down), `cross(f, up)`
is zero and the basis collapses. Pick a different reference up vector when
`|dot(f, up)| > 0.999`.

## Perspective projection

With vertical field of view `fovy`, aspect `a = width / height`, near `n`, far `f`:

```text
t = 1 / tan(fovy / 2)

P = | t/a   0     0                0              |
    |  0    t     0                0              |
    |  0    0  (f+n)/(n-f)   (2*f*n)/(n-f)        |
    |  0    0    -1                0              |
```

The `-1` in the last row is what copies `-z_view` into `w`, producing foreshortening: distant
objects shrink because their `w` is larger. The third row maps `z = -n` to `-1` and
`z = -f` to `+1` in NDC.

*Self-test:* a point at `(0, 0, -n, 1)` must give `ndc.z == -1`; at `(0, 0, -f, 1)`,
`ndc.z == +1`.

For an orthographic projection (useful as a debugging view), drop the divide by setting
`w = 1` and scale `x`, `y`, `z` linearly by the view volume extents.

## Viewport transform

```text
sx = (ndc.x * 0.5 + 0.5) * width
sy = (1 - (ndc.y * 0.5 + 0.5)) * height     # flip: NDC y is up, rows go down
```

Flip exactly once, here. Flipping in both the projection and the viewport yields an
upright image with mirrored geometry, which looks almost right and is hard to spot.

Sample pixel centers at `(sx + 0.5, sy + 0.5)`; sampling at integer corners biases every
edge by half a pixel.

## Edge functions and barycentric coordinates

For a screen-space triangle `p0, p1, p2`:

```text
edge(a, b, c) = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
area          = edge(p0, p1, p2)

# for a sample point p:
w0 = edge(p1, p2, p) / area
w1 = edge(p2, p0, p) / area
w2 = edge(p0, p1, p) / area
inside = (w0 >= 0 and w1 >= 0 and w2 >= 0) or (w0 <= 0 and w1 <= 0 and w2 <= 0)
```

Accepting both sign combinations handles either winding without branching on
`area`'s sign. `area == 0` is a degenerate triangle: skip it, or the normalization divides
by zero.

`area`'s sign is the facing test, and the sign depends on the coordinate frame: front faces
that are counter-clockwise in a `y`-up world become clockwise once the viewport flips `y`
to image rows, so they evaluate to a **negative** `area` there. Verify the sign once with a
known front-facing triangle and record it; guessing produces either an all-culled scene or
no culling at all.

## Perspective-correct interpolation

Screen-space barycentric weights are affine in the projected coordinates, but attributes
in 3D are not. Interpolating them directly produces the classic swimming-texture artifact.
The correct form divides by `w` per vertex:

```text
# per vertex, precompute 1/w at raster time
inv_w_i = 1 / clip_w_i

# interpolate 1/w and the attribute-over-w products
inv_w  = w0*inv_w0 + w1*inv_w1 + w2*inv_w2
attr   = (w0*a0*inv_w0 + w1*a1*inv_w1 + w2*a2*inv_w2) / inv_w
```

`inv_w` is also the natural depth value: larger means nearer. Store it in the depth buffer
and keep the maximum.

Apply the same formula to UVs, normals, and world position. Normals interpolated this way
must be renormalized before use in lighting.

## Color and gamma

Lighting arithmetic is physically linear; display encoding is not. Shade in linear space,
then encode:

```text
srgb(c) = 1.055 * c**(1/2.4) - 0.055   for c > 0.0031308
        = 12.92 * c                    otherwise
```

Decode textures the other way before shading. Skipping both directions is self-consistent
and looks acceptable; applying only one produces washed-out or crushed images. Tone map
(HDR → `[0, 1]`) before the sRGB encode — a Reinhard curve `c / (1 + c)` is enough for a
learning renderer.

## Numeric self-tests worth writing first

Write these as assertions before the first image; each one pins down a convention.

1. `M · identity == M` for a random `M`.
2. `V · (0, 0, 0, 1) == (0, 0, -5, 1)` for the `lookAt` above.
3. `P` maps `z = -n` to `ndc.z = -1` and `z = -f` to `+1`.
4. Barycentric weights at each vertex equal `(1, 0, 0)`, `(0, 1, 0)`, `(0, 0, 1)`.
5. `w0 + w1 + w2 == 1` within `1e-6` for an interior point.
6. Two triangles sharing an edge rasterize with no gap and no overlap at the shared edge
   (count coverage, do not inspect pixels).
7. `reflect(d, n)` with `d = (1, -1, 0)`, `n = (0, 1, 0)` gives `(1, 1, 0)`.
8. A 45° rotation applied twice equals a 90° rotation within `1e-6`.
