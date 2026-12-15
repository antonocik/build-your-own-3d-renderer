# Tutorial Catalog — Build Your Own 3D Renderer

Curated from the `3D Renderer` section of
[codecrafters-io/build-your-own-x](https://github.com/codecrafters-io/build-your-own-x#build-your-own-3d-renderer)
(CC0). Every link below was verified reachable. Annotations describe scope and what each
guide teaches best, so a guide can be matched to a goal rather than to its language.

## Choosing by goal

| Goal | Guide |
|---|---|
| Complete, patient treatment of both raytracing and rasterization | Computer Graphics from Scratch (Gambetta) |
| Understand what a GPU does, via a minimal software renderer | tinyrenderer (ssloy) |
| Ray tracing with a project per concept and reference implementations | Build your own 3D renderer (Avik Das) |
| The canonical, book-length raytracer in C++ | Ray Tracing in One Weekend |
| Ground-truth physics and sampling theory | Physically Based Rendering (pbr-book) |
| Textured walls, a walkable corridor, minimal math | Raycasting engine of Wolfenstein 3D (lodev) |
| TypeScript/JavaScript or C# instead of C++ | Learning to write a 3D soft engine (davrous) |
| Python, with a scene-graph and interaction focus | A 3D Modeller (500 Lines or Less) |
| Video walkthrough of vectors, matrices, projection | Code-It-Yourself! 3D Graphics Engine (javidx9) |
| Deep dives into the theory behind the algorithms | Scratchapixel lessons |

## The tutorials

### Computer Graphics from Scratch — Gabriel Gambetta
`JavaScript / pseudocode` · [gabrielgambetta.com](https://www.gabrielgambetta.com/computer-graphics-from-scratch/00-introduction.html)

The best single starting point. Two independent halves — Part I raytracing (chapters 2–5:
basic raytracing, light, shadows and reflections, extensions) and Part II rasterization
(chapters 6–15: lines, filled triangles, shaded triangles, perspective projection,
describing and rendering a scene, clipping, hidden surface removal, shading, textures,
extensions). Pseudocode keeps the language out of the way.

Use it when the user wants to understand both pipelines, or when a rasterizer needs the
clipping and hidden-surface chapters that most tutorials skip. The raytracing half is the
faster route to a first correct image.

### tinyrenderer — Dmitry Sokolov
`C++` · [github.com/ssloy/tinyrenderer/wiki](https://github.com/ssloy/tinyrenderer/wiki)

A software renderer in roughly 500 lines with no dependencies beyond a TGA writer. The
wiki proceeds: Bresenham line drawing, triangle rasterization and barycentric coordinates,
hidden face removal with a z-buffer, perspective projection, moving the camera with
`lookAt`, shaders, and shadows. Written in an intentionally blunt style that favors
insight over abstraction.

Use it when the goal is the GPU pipeline itself: this is the shortest path from "empty
file" to "textured, depth-tested model with a moving camera". It assumes comfort with C++
and does not explain the matrix math in depth — pair it with `math-primer.md`.

### Build your own 3D renderer — Avik Das
`Java / JavaScript` · [avik-das.github.io/build-your-own-raytracer](https://avik-das.github.io/build-your-own-raytracer/)

A workshop-structured raytracer: rays from the camera to the image plane, the visibility
problem via intersection tests, Phong illumination, shadow rays, recursive reflection, and
distributed ray tracing for anti-aliasing. Each lesson pairs a concept with a project, and
the repository ships one commit per lesson plus tagged "start here" commits.

Use it when the user wants a raytracer with guaranteed working intermediate states —
the tagged commits make it possible to skip ahead when one lesson blocks progress. It is
also the clearest explanation of why distributed (jittered) sampling produces soft
shadows and anti-aliasing from the same mechanism.

### Ray Tracing in One Weekend — Peter Shirley
`C++` · [raytracing.github.io](https://raytracing.github.io/books/RayTracingInOneWeekend.html)

The canonical short book: vectors, a ray class, sphere intersection, surface normals,
diffuse and metal materials, dielectrics with refraction, a movable camera, and depth of
field. Two sequels (…the Next Week, …the Rest of Your Life) add bounding volume
hierarchies, textures, volumetric media, importance sampling, and Monte Carlo theory.

Use it when the user wants a raytracer that produces genuinely attractive images, or
wants a well-tested codebase to compare against. The style is incremental: every chapter
leaves a runnable program. Its camera model is the reference for `raytracer-pipeline.md`.

### Physically Based Rendering: From Theory to Implementation — Pharr, Jakob, Humphreys
`C++` · [pbr-book.org](https://www.pbr-book.org/)

The definitive text on light transport: radiometry, the BRDF, Monte Carlo integration,
sampling and reconstruction, the bidirectional path tracing family. The online edition is
the full book with source.

Use it for reference, not as a first project. It is the right source when a user asks why
an energy-conserving BRDF matters, how a sampling strategy is derived, or what a spectral
renderer requires. Attempting to follow it end to end is a months-long project that
assumes the basics covered elsewhere in this catalog.

### Introduction to Ray Tracing — Scratchapixel
`C++` · [scratchapixel.com](https://www.scratchapixel.com/lessons/3d-basic-rendering/introduction-to-ray-tracing/how-does-it-work)

Lesson-style explanation of how primary rays, intersection, and shading combine into an
image, with the mathematical justification for each step. Part of a larger 3D basic
rendering curriculum.

Use it when the user asks "how does a ray tracer actually work" and wants the theory
before the code, or needs a specific concept (ray-plane vs ray-sphere intersection,
shading models) explained with derivations.

### Rasterization: a Practical Implementation — Scratchapixel
`C++` · [scratchapixel.com](https://www.scratchapixel.com/lessons/3d-basic-rendering/rasterization-practical-implementation/overview-rasterization-algorithm)

The rasterizer counterpart: the rasterization algorithm overview, edge functions and
barycentric coordinates, the depth buffer, and the why behind each choice. Stronger on
derivation than tinyrenderer, slower to a working image.

Use it when a rasterizer needs justification for a step that "just works" in other
tutorials — particularly why barycentric weights and perspective-correct interpolation are
what they are.

### Raycasting engine of Wolfenstein 3D — Lode Vandevenne
`C++` · [lodev.org/cgtutor/raycasting.html](http://lodev.org/cgtutor/raycasting.html)

Grid-based raycasting with DDA traversal, perpendicular-distance fisheye correction,
textured walls, floor and ceiling casting, and sprite rendering with a z-buffer. Comes
with a companion raycasting tutorial series covering rotation, movement, and doors.

Use it for the lowest-effort visible result: a textured first-person corridor in a few
hundred lines with only 2D math. Note the ceiling: this technique renders vertical wall
strips only, so it cannot represent arbitrary 3D geometry, sloped floors, or looking up
and down. Do not oversell it as a general renderer.

### Learning how to write a 3D soft engine from scratch — David Rousset
`C# / TypeScript / JavaScript` · [davrous.com](https://www.davrous.com/2013/06/13/tutorial-series-learning-how-to-write-a-3d-soft-engine-from-scratch-in-c-typescript-or-javascript/)

A multi-part series with the same engine implemented in three languages: rotating a cube
with matrices, then back-face culling and textures, then camera movement, then collision
detection. Runs against an HTML canvas or a WPF/Silverlight surface depending on the
part.

Use it when the user wants TypeScript or JavaScript and a browser-visible result, or wants
to compare the same algorithm across three languages. The engine is deliberately minimal
(no depth sorting beyond painter's order in the early parts), so treat it as a teaching
engine rather than a foundation for a larger one.

### A 3D Modeller — Erick Dransch, in *500 Lines or Less*
`Python` · [aosabook.org](http://aosabook.org/en/500L/a-3d-modeller.html)

A small 3D modelling application: scene graph, transformations, picking and interaction.
Rendering is delegated to OpenGL through PyOpenGL.

Use it for the scene-graph and interaction design, not for the rasterization math — it
does not implement a pipeline. Useful when the user's real goal is an editor or viewer
rather than a renderer, or when a project needs a scene representation above the renderer.

### Code-It-Yourself! 3D Graphics Engine — javidx9 (video)
`C++` · [youtube.com/watch?v=ih20l3pJoeU](https://www.youtube.com/watch?v=ih20l3pJoeU)

Video walkthrough of vectors, matrices, triangle projection, and a console-based renderer,
continuing across a multi-part series into lighting, textures, and clipping. The code
targets the author's `olcConsoleGameEngine` on Windows.

Use it when the user learns better from video, or wants projection and matrix
multiplication explained step by step on screen. The console target is Windows-specific,
so expect to port the drawing layer to a framebuffer for a portable result.

### How to create your own simple 3D render engine in pure Java — Rogach
`Java` · [blog.rogach.org](http://blog.rogach.org/2015/08/how-to-create-your-own-simple-3d-render.html)

A compact walkthrough: matrices, projection, triangle rasterization with a z-buffer, and
texturing, in pure Java with no dependencies.

Use it for Java when tinyrenderer's C++ is not an option and Avik Das's raytracer is the
wrong pipeline. Short enough to read in one sitting, thin on derivation.

## Notes on conventions

Guides disagree on fundamentals. Record the chosen convention in the project before
writing code, and stay consistent:

- **Handedness** — tinyrenderer and many raytracers use right-handed with the camera
  looking down `+z`; OpenGL-style uses right-handed with the camera looking down `-z`;
  Direct3D-style uses left-handed. A sign error here inverts the whole scene.
- **Matrix layout** — row-major (DirectX, many tutorials) versus column-major (OpenGL,
  GLM). Multiplication order flips with the layout.
- **Depth range** — OpenGL maps to `[-1, 1]`, Direct3D to `[0, 1]`.
- **Winding** — counter-clockwise front-facing is the OpenGL default; several tutorials
  use clockwise.
- **`y` axis** — NDC has `y` up, image rows have `y` down.

## Attribution

Tutorial list and links come from `codecrafters-io/build-your-own-x`, released under CC0
by CodeCrafters, Inc. and its contributors. Annotations here are original summaries; cite
the linked authors when reproducing their material.
