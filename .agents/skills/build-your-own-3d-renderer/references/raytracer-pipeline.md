# Ray Tracer Pipeline

A ray tracer answers, for every pixel, "what does this ray see?" The pipeline is one loop
plus a set of intersection routines, and every visual feature is an extra ray cast from the
hit point.

```text
for each pixel:
    accumulate N jittered samples:
        ray = camera_ray(pixel)
        color += trace(ray, depth=0)
    write color / N  → tone map → sRGB → framebuffer

trace(ray, depth):
    hit = nearest intersection over the scene
    if no hit: return background
    if depth exhausted: return ambient only
    color = ambient
    for each light: color += direct light × shadow visibility
    if reflective: color += trace(reflected_ray, depth+1) × reflectivity
    if transmissive: color += trace(refracted_ray, depth+1) × transmittance
    return color
```

## 1. Camera and ray generation

Build an orthonormal basis from the camera:

```text
forward = normalize(target - eye)
right   = normalize(cross(forward, up))
up_cam  = cross(right, forward)
half_h  = tan(fovy / 2)
half_w  = half_h * aspect

# pixel (i, j), j measured from the top row
u = (i + 0.5) / width            # 0 → left
v = (j + 0.5) / height           # 0 → top
sx = (2*u - 1) * half_w
sy = (1 - 2*v) * half_h          # y up in world, rows down in the image

direction = normalize(forward + sx * right + sy * up_cam)
ray = Ray(origin=eye, direction=direction)
```

Sample pixel **centers** and note the `1 - 2*v` flip. Getting both wrong is the usual cause
of an image that is upside down and half a pixel off.

For depth of field, offset the origin on a disc of radius `aperture` and aim at a focal
point along the original ray at distance `focus_dist`.

## 2. Intersections

Return a hit record, or nothing:

```text
Hit = { t, point, normal, material, front_face }
```

Set `front_face` by `dot(direction, outward_normal) < 0` and flip the normal when the ray
hits from inside. Every shading calculation afterwards assumes the normal faces the ray,
and refraction depends on knowing which side was hit.

**Sphere** — solve `|o + t·d - c|² = r²`:

```text
oc = o - c
a  = dot(d, d)          # 1 for normalized d
b  = 2 * dot(oc, d)
c_ = dot(oc, oc) - r*r
disc = b*b - 4*a*c_
if disc < 0: no hit
t = (-b - sqrt(disc)) / (2*a)
if t < t_min: use the far root (-b + sqrt(disc)) / (2*a)
```

**Plane** — `t = dot(p0 - o, n) / dot(d, n)`; reject `|dot(d, n)| < epsilon` (parallel).

**Triangle** — Möller–Trumbore, no precomputed plane needed:

```text
e1 = v1 - v0;  e2 = v2 - v0
p  = cross(d, e2)
det = dot(e1, p)
if |det| < EPS: no hit              # ray parallel to the triangle
inv = 1 / det
tv  = o - v0
u   = dot(tv, p) * inv
if u < 0 or u > 1: no hit
q = cross(tv, e1)
v = dot(d, q) * inv
if v < 0 or u + v > 1: no hit
t = dot(e2, q) * inv
```

**AABB (slab test)** — for the acceleration structure:

```text
for each axis:
    t0 = (min[axis] - o[axis]) / d[axis]
    t1 = (max[axis] - o[axis]) / d[axis]
    if d[axis] == 0 and (o[axis] < min or o[axis] > max): miss
    t_near = max(t_near, min(t0, t1))
    t_far  = min(t_far,  max(t0, t1))
hit if t_near <= t_far and t_far > t_min
```

Handle division by zero by relying on IEEE infinities rather than branching, or guard
explicitly — either is fine, but be consistent so the slab test does not silently miss
axis-aligned rays.

## 3. Shading

```text
N = hit.normal (already facing the ray)
L = normalize(light_pos - hit.point)        # or -light_dir for a directional light
shadowed = any_hit(Ray(hit.point + N*EPS, L), t_max=distance_to_light))

if not shadowed:
    lambert  = max(0, dot(N, L)) * albedo / π
    H        = normalize(L + (-ray.direction))
    specular = max(0, dot(N, H))**shininess
    color  += (lambert + specular) * light_color
```

`EPS` is the shadow-ray offset. Too small and the ray re-hits the surface (shadow acne);
too large and thin geometry stops casting (light leaks). Start at `1e-4` relative to scene
scale and tune per scene.

The `1/π` factor is what makes Lambert physically correct. Most tutorials omit it and
compensate with brighter lights; omitting it is fine for a learning renderer as long as the
intensity is consistent across materials.

## 4. Reflection

```text
r = reflect(ray.direction, N)               # d - 2*dot(d,N)*N
color += trace(Ray(hit.point + N*EPS, r), depth+1) * reflectivity
```

Metals reflect with the base color as tint; dielectrics reflect white. A reflection
coefficient from Schlick's approximation is better than a constant:

```text
f0 = ((n1 - n2) / (n1 + n2))**2
fresnel = f0 + (1 - f0) * (1 - cos θ)**5
```

## 5. Refraction

```text
eta = n1 / n2
cosi = min(1, max(-1, dot(d, N)))
sin2t = eta**2 * (1 - cosi**2)
if sin2t > 1: total internal reflection → reflect instead
cost = sqrt(1 - sin2t)
t_dir = eta*d + (eta*cosi - cost)*N
color += trace(Ray(hit.point - N*EPS, t_dir), depth+1) * transmittance
```

Offset the origin **against** the normal when leaving the surface, or the ray immediately
re-hits the same surface. Combine reflection and refraction with the Fresnel weight so glass
looks like glass rather than plastic.

## 6. Sampling and anti-aliasing

One ray per pixel gives hard, jagged edges. Take `N` stratified samples per pixel:

```text
for si in range(n):
    for sj in range(n):
        jx = (si + random()) / n
        jy = (sj + random()) / n
        color += trace(camera_ray(i + jx, j + jy))
```

Stratified sampling converges much faster than pure random. Soft shadows and glossy
reflections use the same mechanism with a small cone or lobe instead of a single direction.

## 7. Acceleration

A scene of a few hundred triangles does not need it. Beyond that, brute force is
`O(pixels × samples × triangles)` and stalls.

A BVH is the standard answer: build a binary tree over triangle bounding boxes with a median
or SAH split, then traverse depth-first, testing the ray against node AABBs and skipping
subtrees whose entry distance exceeds the best hit so far.

```text
nearest(ray, node, best):
    if not intersect_aabb(ray, node.box, best.t): return best
    if node is leaf: test triangles
    else: visit the nearer child first
```

Practical checks: count intersection tests per pixel before and after — a working BVH
reduces it by one to three orders of magnitude. If it does not, the box test or the early
rejection is wrong.

## 8. Tone mapping and output

Radiance values exceed `1.0` once reflections and multiple lights stack. Map to displayable
range before the sRGB encode:

```text
c = c / (1 + c)                 # Reinhard, simple and adequate
c = srgb(clamp(c, 0, 1))
```

Gamma-encode exactly once, on output. Applying it to intermediate radiance darkens
multi-bounce reflections in a way that is easy to misread as a bug.

## 9. Convergence expectations

Set expectations before optimizing: 16 samples per pixel with 5 bounces and a 500-triangle
scene is seconds in C++ and minutes in pure Python. Reduce resolution during development,
then raise it for the final render.

## 10. Debugging order

1. **Ray directions** — render the direction as RGB (`0.5 + 0.5·d`). It must be a smooth
   gradient from the center of the image, not uniform or clipped.
2. **Normals as color** — should look like a pastel sphere/plane, no hard bands.
3. **Depth as gray** — nearer is brighter or darker consistently, never banded.
4. **`t` values** — negative `t` means an intersection behind the origin; the `t_min`
   filter is missing.
5. **One pixel, printed** — dump every candidate hit for pixel `(0, 0)` and check by hand.
   This resolves more bugs than any visual inspection.
6. **Shadow acne** — acne is a near-black speckle on lit surfaces; light leak is a bright
   band at contact points.
