# Debugging: Symptom → Cause → Fix

Renderer bugs are almost never in the code just written. They are convention mismatches
from three stages earlier, or a missing pipeline stage that only shows up in some camera
positions. Work from symptom to cause rather than rereading the last diff.

## Fast table

| Symptom | Most likely cause | Fix |
|---|---|---|
| Uniform black image | Everything clipped; `w <= 0` for all vertices; or all faces culled | Print `clip.w` for one vertex; check the cull sign |
| Blank but non-black (background only) | Camera looking away; wrong view matrix; geometry outside frustum | Render the view-space positions as color; verify `lookAt` self-test |
| Image upside down | `y` flipped twice, or not at all | Flip once in the viewport transform only |
| Mirror image (left/right swapped) | Handedness mismatch, or an odd number of axis flips | Check `cross` order in `lookAt` and the projection sign |
| Depth order inverted | Storing `z` and keeping the minimum, or `1/w` and keeping the minimum | Pick one convention: `1/w` → keep max; NDC `z` → keep min |
| Model invisible only when close to camera | No near-plane clipping | Clip in homogeneous space; fan-triangulate |
| Long slivers across the screen | Vertex behind the eye being divided | Same fix: near-plane clipping |
| Cracks between adjacent triangles | Sampling at integer corners; no fill rule | Sample pixel centers; add a top-left rule |
| Double-bright edges with blending | Shared edges shaded twice | Top-left fill rule |
| Textures swim/bend with distance | Linear screen-space UV interpolation | Interpolate `u/w`, `v/w`, `1/w`, divide per pixel |
| Highlight looks wrong or flat | Specular computed from vertex colors (Gouraud) | Shade per fragment |
| Surface black on the lit side | Normal pointing inward; light direction sign; `dot(N, L)` clamped to 0 | Flip the normal, verify with the normal-as-RGB debug view |
| Whole model flickers/vanishes when rotating | Degenerate triangles producing NaN | Skip `abs(area) < eps`; guard zero-length normalizes |
| Shadow acne (speckled dark dots) | Shadow ray origin exactly on the surface | Offset by `N * 1e-4` (scene-scale relative) |
| Light leaking at contact points | Epsilon too large, or no backface check on shadow rays | Reduce epsilon; test only front-facing geometry |
| Glass looks like black plastic | Refraction ignores Fresnel, or total internal reflection unhandled | Weight reflection/refraction by Schlick; reflect when `sin²θt > 1` |
| Washed-out or crushed colors | sRGB applied in one direction only | Decode textures, shade linear, encode output once |
| Banding in gradients | 8-bit intermediate buffers | Keep float buffers, quantize only at write |
| Renderer slows to a crawl with more triangles | Brute-force intersections | BVH; measure intersection count per pixel |

## The four convention traps

### 1. Matrix layout and multiplication order

Row-major storage with `v' = M·v` and column-major storage with `v' = Mᵀ·v` are both
common. If the scene appears rotated or scaled oddly but not nonsensically, suspect a
transposed matrix: transposing an affine matrix keeps translation in a "sort of plausible"
place, so the image looks wrong rather than broken.

Diagnostic: apply a pure translation to a point and check it moved along the expected axis.
Then apply a pure rotation and check the axis it rotated about.

### 2. Handedness and the sign of `z`

Right-handed with the camera looking down `-z` (OpenGL) versus `+z` (many raytracers)
differs by one sign in the view matrix. Symptoms are a mirrored scene or geometry behind
the camera rendering in front of it.

Diagnostic: place a marker at `(0, 0, -5)` and at `(0, 0, +5)` in view space. Exactly one
should be visible with the camera at the origin.

### 3. Winding order

Counter-clockwise front-facing in a `y`-down screen space looks clockwise numerically. Verify
with one known triangle instead of reasoning about it: put a triangle with known winding in
front of the camera, print the signed area, and record the sign that should survive culling.

### 4. Depth range

`[-1, 1]` (OpenGL) versus `[0, 1]` (Direct3D, Vulkan). Mixing them halves the depth
precision and can clip the far half of the scene. Pick one, write it in the README, and
assert it with the `z = -n → -1` self-test.

## Non-obvious bugs worth knowing

**Half-pixel offset.** Sampling at `px` instead of `px + 0.5` shifts every triangle by half
a pixel. Adjacent triangles then either overlap or leave a one-pixel gap, and the whole
scene looks slightly soft or seamed. Cheap to check: render two triangles forming a quad and
count total coverage — it must equal `width × height` exactly.

**Normal transform.** Normals transformed by the model matrix (instead of its inverse
transpose) are wrong under non-uniform scale. The error is subtle: lighting on stretched
geometry looks "a bit off", never obviously broken. Use the inverse transpose of the upper
3×3 and renormalize.

**Interpolated normals not renormalized.** Interpolating unit normals does not produce unit
normals. Feeding them to `dot(N, L)` without normalizing darkens surfaces non-linearly and
makes specular highlights mushy.

**Integer overflow in edge functions.** With large coordinates, `(b.x-a.x)*(c.y-a.y)` can
overflow 32-bit integers in C/C++/Java and flip the inside test for some triangles. Use
64-bit or floats.

**Aspect ratio applied twice.** Scaling `x` by aspect in the projection and again in the
viewport squashes the image. Apply it once, in the projection.

**Uninitialized depth buffer.** Zero-initialized `1/w` buffers reject everything nearer than
infinity only if the test is `>`. Zero-initialized NDC-`z` buffers accept everything. The
symptom is either "nothing renders" or "the last triangle always wins" — check the buffer
init alongside the comparison.

**Random without a seed.** Reproducible images need a fixed seed. A raytracer that changes
slightly every run makes regression diffing impossible.

## When stuck, bisect the pipeline

Dump intermediate values for a single vertex or pixel and walk the stages:

```text
model → world → view → clip → ndc → screen → fragment
```

At each stage, compare against a hand-computed value. The first stage that disagrees is the
bug. This is faster than any amount of staring at the final image, and it is the same
technique that makes the milestone checkpoints in `SKILL.md` reliable.

For a rasterizer, the complementary bisect is on a single triangle: render only that
triangle, with the depth test off, then with culling off, then with shading replaced by a
constant color. Each toggle isolates one stage.
