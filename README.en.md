# build-your-own-3d-renderer

An [OpenHands](https://docs.openhands.dev/overview/skills) skill for building a 3D renderer
from scratch — no OpenGL, no three.js, no graphics library. Every stage of the pipeline is
written by hand.

![Reference render](preview.png)

The image above comes from [`assets/minimal-rasterizer.py`](.agents/skills/build-your-own-3d-renderer/assets/minimal-rasterizer.py)
in this repo: a cube with a depth buffer, backface culling, Blinn-Phong shading, and PPM
output, with zero external dependencies.

**Baca dalam:** [Bahasa Indonesia](README.md)

## What this is

The tutorial list is taken from the **3D Renderer** section of
[codecrafters-io/build-your-own-x](https://github.com/codecrafters-io/build-your-own-x#build-your-own-3d-renderer)
(CC0). That list is good at finding a tutorial, but it does not answer the three questions
that usually stall a renderer project: what order to build things in, which convention to
pick, and how to prove a render is correct without relying on your eyes. This skill fills
those gaps.

The skill triggers on requests such as "build a 3D renderer from scratch", "write a software
rasterizer", "build a ray tracer", or "render 3D without a graphics library".

## Contents

```
.agents/skills/build-your-own-3d-renderer/
├── SKILL.md                       path selection, milestones, verification
├── references/
│   ├── tutorial-catalog.md        12 tutorials, annotated by language and path
│   ├── math-primer.md             vectors, matrices, lookAt, projection, barycentrics
│   ├── rasterizer-pipeline.md     the software rasterizer, stage by stage
│   ├── raytracer-pipeline.md      ray generation, intersections, shadows, refraction, BVH
│   └── pitfalls.md                symptom → cause → fix
├── assets/
│   └── minimal-rasterizer.py      reference rasterizer, ~400 lines, no dependencies
└── scripts/
    └── check_render.py            render validator, usable as a build gate
```

| File | Purpose |
|---|---|
| `SKILL.md` | Path selection table (rasterizer / ray tracer / raycaster / PBRT), milestones M0–M7 with acceptance checks, verification strategy, ordered bug expectations |
| `tutorial-catalog.md` | 12 tutorials with notes on what each teaches best, when to pick it, and where it stops |
| `math-primer.md` | Derivations for `lookAt` and the projection matrix, edge functions, perspective-correct interpolation, sRGB, plus 8 numeric self-tests |
| `rasterizer-pipeline.md` | Framebuffer, clipping, triangle fill, depth test, fill rule, shading, textures, anti-aliasing |
| `raytracer-pipeline.md` | Camera, sphere/plane/triangle/AABB intersections, shadow rays, reflection, refraction, sampling, BVH |
| `pitfalls.md` | Symptom → cause → fix, including the four convention traps (matrix layout, handedness, winding, depth range) |
| `minimal-rasterizer.py` | A correct, runnable reference: milestone target, oracle when your own code misbehaves, and diffing baseline |
| `check_render.py` | Turns "looks fine" into pass/fail: size, color count, content coverage, bounding box, blank-image detection |

## Usage

Copy the skill into your repo:

```bash
git clone https://github.com/antonocik/build-your-own-3d-renderer.git
mkdir -p .agents/skills
cp -r build-your-own-3d-renderer/.agents/skills/build-your-own-3d-renderer .agents/skills/
```

Then ask your agent something like _"write a software rasterizer in Python that renders a cube
with a depth buffer and shading"_. The skill picks the path, splits the work into milestones,
and verifies each one.

You can also run it without an agent:

```bash
cd .agents/skills/build-your-own-3d-renderer

# numeric checks plus a draw-order invariance test
python3 assets/minimal-rasterizer.py --selftest

# render a cube at 800x600 with 4x supersampling
python3 assets/minimal-rasterizer.py --out cube.ppm --width 800 --height 600 --ss 2

# validate the result
python3 scripts/check_render.py cube.ppm --expect-size 800x600 --min-colors 64 --save-png cube.png
```

Example validator output:

```console
$ python3 assets/minimal-rasterizer.py --out preview.ppm --width 640 --height 480 --ss 2
wrote preview.ppm (640x480)
$ python3 scripts/check_render.py preview.ppm
file      preview.ppm
size      640x480
colors    239 (dominant (159, 112, 118) at 12.9%)
background 100 color(s) [border], 70.0% of pixels
content   30.0%, bbox [162, 86, 520, 438]
luminance mean 111.83, stddev 36.63
PASS
```

`check_render.py` exits non-zero when the image is blank, the size is wrong, or the content
does not match expectations — so it drops straight into CI as a gate.

## Milestones

| Stage | Target | Check |
|---|---|---|
| M0 | Framebuffer and PPM output | correct size, smooth gradient |
| M1 | Lines (DDA / Bresenham) | diagonals reach all four corners, no gaps |
| M2 | Triangle fill (edge functions) | two triangles cover the screen, every pixel shaded once |
| M3 | Transform chain and backface culling | one projected vertex matches hand arithmetic |
| M4 | Depth buffer (`1/w`) | swapped draw order produces a byte-identical image |
| M5 | Blinn-Phong shading | smooth falloff, no face fully black |
| M6 | Perspective-correct interpolation | straight lines in a texture stay straight |
| M7 | Near-plane clipping, sRGB, supersampling, OBJ | camera inside the cube produces no artifacts |

## Curated tutorials

| Language | Tutorial | Best for |
|---|---|---|
| JS / pseudocode | [Computer Graphics from Scratch](https://www.gabrielgambetta.com/computer-graphics-from-scratch/00-introduction.html) | Best starting point; covers raytracing and rasterization |
| C++ | [tinyrenderer](https://github.com/ssloy/tinyrenderer/wiki) | Shortest path to a first image |
| Java / JS | [Build your own 3D renderer](https://avik-das.github.io/build-your-own-raytracer/) | Ray tracer with per-lesson reference commits |
| C++ | [Ray Tracing in One Weekend](https://raytracing.github.io/books/RayTracingInOneWeekend.html) | A raytracer that produces genuinely good images |
| C++ | [Physically Based Rendering](https://www.pbr-book.org/) | Reference for light transport theory |
| C++ | [Introduction to Ray Tracing](https://www.scratchapixel.com/lessons/3d-basic-rendering/introduction-to-ray-tracing/how-does-it-work) | Theory with derivations |
| C++ | [Rasterization: a Practical Implementation](https://www.scratchapixel.com/lessons/3d-basic-rendering/rasterization-practical-implementation/overview-rasterization-algorithm) | Why each rasterizer step works |
| C++ | [Raycasting engine of Wolfenstein 3D](http://lodev.org/cgtutor/raycasting.html) | Fastest visible result: a textured corridor |
| C# / TS / JS | [3D soft engine from scratch](https://www.davrous.com/2013/06/13/tutorial-series-learning-how-to-write-a-3d-soft-engine-from-scratch-in-c-typescript-or-javascript/) | One engine, three languages |
| Python | [A 3D Modeller](http://aosabook.org/en/500L/a-3d-modeller.html) | Scene graph and interaction, not rasterization |
| C++ (video) | [Code-It-Yourself! 3D Graphics Engine](https://www.youtube.com/watch?v=ih20l3pJoeU) | Learning from video, step by step |
| Java | [Simple 3D render engine in pure Java](http://blog.rogach.org/2015/08/how-to-create-your-own-simple-3d-render-engine.html) | Compact Java version |

Per-tutorial detail, including limitations, is in
[`tutorial-catalog.md`](.agents/skills/build-your-own-3d-renderer/references/tutorial-catalog.md).

## Status

All 12 tutorial links verified live. `minimal-rasterizer.py --selftest` passes 9 of 9 numeric
checks, an 800×600 render takes about a second (about five with 4x supersampling), and
repeated runs are byte-identical.

## License

Released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), matching the
upstream repository. The tutorial list comes from `codecrafters-io/build-your-own-x`; the
annotations, code, and verification tooling are additions.
