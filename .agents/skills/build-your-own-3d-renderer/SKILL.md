---
name: build-your-own-3d-renderer
description: This skill should be used when the user asks to "build a 3D renderer from scratch", "write a software rasterizer", "build a ray tracer", "make a raycaster", "render 3D without OpenGL", "implement a graphics pipeline", "buat 3D renderer dari nol", "bikin ray tracer sendiri", or "render 3D tanpa library grafis". Curates the 3D renderer tutorial set from codecrafters-io/build-your-own-x and adds a milestone plan with objective checkpoints, a math primer, pipeline references, a working baseline rasterizer, and render verification tooling.
---

# Build Your Own 3D Renderer

## Purpose

Turn 3D geometry into an image using only the standard library of a general-purpose
language — no OpenGL, Vulkan, Direct3D, three.js, PIL, or numpy for the pipeline itself.
The learning happens in the pipeline, so outsourcing any stage defeats the exercise.

This skill provides the curated tutorial set from
[codecrafters-io/build-your-own-x](https://github.com/codecrafters-io/build-your-own-x#build-your-own-3d-renderer),
a staged plan whose checkpoints are objectively testable, the reference math that
renderer tutorials usually skim, and tooling to prove an output image is correct rather
than merely non-empty.

## Ground rules

- Write the vector, matrix, rasterization, and shading code by hand. A math helper for
  `sqrt` is fine; a matrix library is not.
- Emit a file on every run so progress is diffable. PPM (`P6`) needs no dependencies:
  `P6\n<width> <height>\n255\n` followed by raw RGB bytes.
- Fix the scene, camera, and resolution early. Changing them mid-build makes visual
  regressions impossible to attribute.
- Checkpoint after every stage. A renderer that is "almost right" produces plausible
  images with wrong depth, wrong winding, or wrong interpolation — and those bugs
  survive for hours when the only test is "it looks 3D".

## Step 1 — Choose the pipeline

Pick one path before writing code. Each path has a different first milestone and a
different set of traps.

| Path | Best when the goal is | Difficulty | First meaningful image |
|---|---|---|---|
| Software rasterizer | Understanding the GPU pipeline: transforms, triangle fill, depth buffer, perspective-correct interpolation | Medium | Flat-shaded cube, then textured cube |
| Ray tracer | Photorealism: shadows, reflection, refraction, anti-aliasing, global-ish light | Medium | Spheres on a plane with soft shadow |
| Raycaster (Wolfenstein style) | Fastest visible win: a textured corridor you can walk down | Low | Textured walls at fixed camera |
| Physically based (PBRT) | Learning light transport properly, spectral rendering | High | Requires building an infrastructure first |

Default recommendation: **rasterizer** when the user says "renderer", "engine", or
"how does a GPU work"; **ray tracer** when the user says "realistic", "shadows", or
"reflections"; **raycaster** when the user wants something playable quickly.

If the user asks for WebGL, three.js, or shader code instead of a from-scratch
implementation, confirm the intent first — that is a different exercise with a different
reference set, and the from-scratch math below does not apply.

## Step 2 — Pair the path with a tutorial

Use `references/tutorial-catalog.md` to choose a guide by language and path. Match the
tutorial's language to the language the user wants to write, not the other way around;
transliterating a C++ tutorial into Python costs less than fighting an unfamiliar
language while also learning graphics.

Do not follow two tutorials at once. They disagree on conventions (row-major vs
column-major matrices, left- vs right-handed coordinates, `z` range, winding order),
and mixing them produces the most common failure mode: a black image with no error.

## Step 3 — Build in milestones

Each milestone below has an acceptance check. Do not start the next milestone until the
current check passes; renderer bugs are cumulative and a failure at M5 is usually a
mistake at M2.

**M0 — Image output.** Allocate a framebuffer, fill it with a vertical gradient, write a
PPM.
*Check:* `python scripts/check_render.py out.ppm --expect-size 800x600 --min-colors 32`
reports the correct size and a smooth gradient.

**M1 — Line drawing.** Implement DDA or Bresenham. Draw the framebuffer border and both
diagonals.
*Check:* diagonals reach all four corners with no gaps and no repeated pixels.

**M2 — Triangle fill.** Barycentric or edge-function rasterization over the triangle's
screen-space bounding box, clamped to the framebuffer.
*Check:* two triangles covering the whole screen leave no uncovered pixel and shade
every pixel exactly once. Verify with a coverage counter buffer, not by eye.

**M3 — 3D transform chain.** Model → world → view (`lookAt`) → perspective → viewport,
with the perspective divide. Include backface culling via signed screen-space area.
*Check:* project a vertex whose screen position was computed by hand — for a cube spanning
`[-1, 1]`, the corner `(1, 1, 1)` — and confirm the pixel coordinates match the arithmetic.
Then confirm a closed cube shows only its three front faces.

**M4 — Depth buffer.** Interpolate `1/w` across the triangle and keep the nearest
fragment.
*Check:* render two overlapping triangles, then render them again in swapped draw order.
The two images must be identical byte for byte. If they differ, depth is being ignored.

**M5 — Shading.** Flat normal per face, then per-pixel Blinn-Phong with one directional
light plus ambient.
*Check:* a sphere or cube shows a smooth brightness falloff, no face is uniformly black,
and no face is brighter than the light allows. Confirm the light direction by flipping it
and seeing the highlight move.

**M6 — Perspective-correct attributes.** Interpolate `u/w`, `v/w`, and `1/w`, then divide
per pixel; use the same path for normals and world position.
*Check:* texture a long floor quad at a grazing angle. Straight lines in the texture must
stay straight; linear (incorrect) interpolation bends them.

**M7 — Robustness.** Near-plane clipping, degenerate-triangle rejection, sRGB output
conversion, supersampling for anti-aliasing, then OBJ loading.
*Check:* move the camera inside the cube. The image must not explode into garbage
triangles, which is what unclipped geometry does behind the eye.

## Step 4 — Verify with numbers, not impressions

Rendering is visual, so "looks fine" hides real defects. Apply at least three objective
checks per milestone:

1. **Structural** — dimensions, file format, and distinct-color count via
   `scripts/check_render.py`.
2. **Invariance** — results that must not depend on something: draw order, triangle
   winding after a double flip, or camera roll about the view axis for a symmetric scene.
3. **Analytic probes** — compute an expected pixel or brightness by hand and assert it
   within tolerance. Projection and shading both admit closed-form answers for a single
   point.

Add a small golden-image regression: commit one reference PPM per milestone and diff
later renders against it with a per-channel tolerance of 1–2 to absorb rounding.

## Step 5 — Expect these bugs, in this order

These account for most failures. Full explanations and fixes are in
`references/pitfalls.md`.

- **Black or blank image** — usually a convention mismatch: wrong matrix order, all
  faces culled by inverted winding, or the near plane clipping everything. Print a
  vertex's clip-space `w` first; `w <= 0` means the vertex is behind the eye.
- **Depth order inverted** — storing `z` and keeping the minimum, when the projection
  makes larger `1/w` nearer. Store `1/w` and keep the maximum, or map depth to `[0, 1]`
  and keep the minimum, but never mix.
- **Textures swim and bend** — interpolating `u` and `v` linearly in screen space
  instead of `u/w`, `v/w`, `1/w`.
- **Upside-down or mirrored image** — NDC has `y` up, image rows have `y` down. Flip
  exactly once, at the viewport transform.
- **Shadow acne / light leaks** — ray-traced shadow rays need a small epsilon along the
  normal; too large and thin geometry leaks light.
- **Everything is too bright or too dark** — lighting computed in sRGB space. Convert
  textures to linear, shade, then encode to sRGB on output.
- **Seams between adjacent triangles** — floating-point fill-rule gaps. Apply a
  top-left fill rule or bias edge functions, rather than enlarging triangles.

## Step 6 — Extend only after the core is correct

Ordered by value per hour: wireframe overlay → backface culling debug view → normal
visualization → texture mapping with mipmaps → specular maps → simple shadow map →
BVH for ray tracing → motion (orbit the camera and write numbered frames).

## Additional Resources

### Reference files

- **`references/tutorial-catalog.md`** — the curated 3D renderer tutorials from
  build-your-own-x, annotated with language, path, scope, and what each teaches best.
- **`references/math-primer.md`** — vectors, matrices, homogeneous coordinates, the
  projection and `lookAt` derivations, barycentric coordinates, and interpolation.
- **`references/rasterizer-pipeline.md`** — the software rasterizer stage by stage, with
  code sketches for triangle fill, depth, culling, and shading.
- **`references/raytracer-pipeline.md`** — ray generation, intersection tests, shadow and
  reflection rays, refraction, sampling, and acceleration structures.
- **`references/pitfalls.md`** — symptom-to-cause debugging table with fixes.

### Assets

- **`assets/minimal-rasterizer.py`** — a complete, dependency-free reference rasterizer
  that renders a shaded, depth-tested cube to PPM, roughly 200 lines. Use it as the target
  for M0–M5, as a correctness oracle when the user's own implementation misbehaves, and as
  a diffing baseline. `--selftest` runs the numeric checks from `math-primer.md` plus a
  draw-order invariance test; `--ss 2` supersamples; `--width/--height` set the output size.
  Read it only when needed.

### Scripts

- **`scripts/check_render.py`** — validates a PPM render: size, distinct colors, content
  coverage and bounding box against an inferred or explicit background, plus a blank-image
  failure. Exits non-zero on failure so it can gate a build. `--save-png` writes a
  dependency-free PNG preview for visual inspection.

### Attribution

The tutorial list derives from `codecrafters-io/build-your-own-x`, released under CC0.
Cite the original authors when reproducing tutorial content.
