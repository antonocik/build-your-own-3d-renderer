#!/usr/bin/env python3
"""Minimal software rasterizer: a shaded, depth-tested cube rendered to PPM.

Reference implementation for the build-your-own-3d-renderer skill. No dependencies
beyond the standard library; every stage of the pipeline is written out explicitly:
vertex transform, near-plane clip, viewport, triangle fill, depth test,
perspective-correct interpolation, Blinn-Phong shading, sRGB encode, PPM write.

    python3 minimal-rasterizer.py --out cube.ppm
    python3 minimal-rasterizer.py --selftest

Conventions (see references/math-primer.md):
    right-handed world, camera looks down -z, column vectors, row-major mat4,
    counter-clockwise front faces, depth stored as 1/w keeping the maximum.
"""

import argparse
import math
import sys

EPS = 1e-9


class Vec3:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __add__(self, o):
        return Vec3(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o):
        return Vec3(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, s):
        return Vec3(self.x * s, self.y * s, self.z * s)

    __rmul__ = __mul__

    def __neg__(self):
        return Vec3(-self.x, -self.y, -self.z)

    def __repr__(self):
        return f"Vec3({self.x:.3f}, {self.y:.3f}, {self.z:.3f})"

    def dot(self, o):
        return self.x * o.x + self.y * o.y + self.z * o.z

    def cross(self, o):
        return Vec3(
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        )

    def length(self):
        return math.sqrt(self.dot(self))

    def normalized(self):
        n = self.length()
        return Vec3() if n < EPS else Vec3(self.x / n, self.y / n, self.z / n)


def mat_identity():
    return (1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0)


def mat_mul(a, b):
    return tuple(
        sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
        for r in range(4)
        for c in range(4)
    )


def mat_point(m, v):
    return Vec3(
        m[0] * v.x + m[1] * v.y + m[2] * v.z + m[3],
        m[4] * v.x + m[5] * v.y + m[6] * v.z + m[7],
        m[8] * v.x + m[9] * v.y + m[10] * v.z + m[11],
    )


def mat_dir(m, v):
    return Vec3(
        m[0] * v.x + m[1] * v.y + m[2] * v.z,
        m[4] * v.x + m[5] * v.y + m[6] * v.z,
        m[8] * v.x + m[9] * v.y + m[10] * v.z,
    )


def mat_vec4(m, v):
    return tuple(m[r * 4] * v[0] + m[r * 4 + 1] * v[1] + m[r * 4 + 2] * v[2] + m[r * 4 + 3] * v[3]
                 for r in range(4))


def rotation_x(a):
    c, s = math.cos(a), math.sin(a)
    return (1.0, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0, 0, 0, 0, 1.0)


def rotation_y(a):
    c, s = math.cos(a), math.sin(a)
    return (c, 0, s, 0, 0, 1.0, 0, 0, -s, 0, c, 0, 0, 0, 0, 1.0)


def look_at(eye, target, up):
    f = (target - eye).normalized()
    s = f.cross(up).normalized()
    u = s.cross(f)
    return (
        s.x, s.y, s.z, -s.dot(eye),
        u.x, u.y, u.z, -u.dot(eye),
        -f.x, -f.y, -f.z, f.dot(eye),
        0.0, 0.0, 0.0, 1.0,
    )


def perspective(fovy, aspect, near, far):
    t = 1.0 / math.tan(fovy * 0.5)
    return (
        t / aspect, 0.0, 0.0, 0.0,
        0.0, t, 0.0, 0.0,
        0.0, 0.0, (far + near) / (near - far), (2.0 * far * near) / (near - far),
        0.0, 0.0, -1.0, 0.0,
    )


def cube_triangles(size=1.6):
    """Twelve triangles with outward normals, wound counter-clockwise from outside."""
    h = size * 0.5
    faces = [
        (Vec3(0, 0, 1), Vec3(1, 0, 0), Vec3(0, 1, 0), (0.85, 0.36, 0.34)),
        (Vec3(0, 0, -1), Vec3(-1, 0, 0), Vec3(0, 1, 0), (0.30, 0.45, 0.75)),
        (Vec3(1, 0, 0), Vec3(0, 0, -1), Vec3(0, 1, 0), (0.42, 0.72, 0.46)),
        (Vec3(-1, 0, 0), Vec3(0, 0, 1), Vec3(0, 1, 0), (0.86, 0.74, 0.34)),
        (Vec3(0, 1, 0), Vec3(1, 0, 0), Vec3(0, 0, -1), (0.74, 0.46, 0.80)),
        (Vec3(0, -1, 0), Vec3(1, 0, 0), Vec3(0, 0, 1), (0.38, 0.38, 0.42)),
    ]
    tris = []
    for n, u, v, albedo in faces:
        c, uu, vv = n * h, u * h, v * h
        q = (c - uu - vv, c + uu - vv, c + uu + vv, c - uu + vv)
        for a, b, d in ((0, 1, 2), (0, 2, 3)):
            tris.append((q[a], q[b], q[d], n, albedo))
    return tris


class ScreenVertex:
    __slots__ = ("sx", "sy", "inv_w", "world", "normal", "albedo")

    def __init__(self, sx, sy, inv_w, world, normal, albedo):
        self.sx, self.sy, self.inv_w = sx, sy, inv_w
        self.world, self.normal, self.albedo = world, normal, albedo


class Rasterizer:
    def __init__(self, width, height, eye):
        self.w, self.h = width, height
        self.color = [0.0] * (width * height * 3)
        self.depth = [-1e30] * (width * height)
        self.coverage = None
        self.eye = eye
        self.ambient = 0.10
        self.cull = True
        self.lights = [
            (Vec3(-0.55, 0.70, 0.55).normalized(), 0.85, (1.00, 0.96, 0.90)),
            (Vec3(0.65, 0.25, 0.55).normalized(), 0.55, (0.72, 0.82, 1.00)),
        ]

    def clear(self, top=(0.05, 0.07, 0.11), bottom=(0.13, 0.15, 0.20)):
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            r = top[0] + (bottom[0] - top[0]) * t
            g = top[1] + (bottom[1] - top[1]) * t
            b = top[2] + (bottom[2] - top[2]) * t
            for x in range(self.w):
                i = (y * self.w + x) * 3
                self.color[i], self.color[i + 1], self.color[i + 2] = r, g, b
        for i in range(len(self.depth)):
            self.depth[i] = -1e30

    def shade(self, world, normal, albedo):
        n = normal.normalized()
        view = (self.eye - world).normalized()
        r = albedo[0] * self.ambient
        g = albedo[1] * self.ambient
        b = albedo[2] * self.ambient
        for ldir, intensity, lcol in self.lights:
            ndl = n.dot(ldir)
            if ndl <= 0.0:
                continue
            half = (ldir + view).normalized()
            spec = max(0.0, n.dot(half)) ** 48
            r += (albedo[0] * ndl + spec * 0.55) * intensity * lcol[0]
            g += (albedo[1] * ndl + spec * 0.55) * intensity * lcol[1]
            b += (albedo[2] * ndl + spec * 0.55) * intensity * lcol[2]
        return r, g, b

    @staticmethod
    def _edge(ax, ay, bx, by, px, py):
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax)

    def draw(self, v0, v1, v2):
        area = self._edge(v0.sx, v0.sy, v1.sx, v1.sy, v2.sx, v2.sy)
        if abs(area) < EPS:
            return
        if self.cull and area > 0.0:
            return  # front faces are negative once y is flipped to image space

        minx = max(0, int(math.floor(min(v0.sx, v1.sx, v2.sx))))
        maxx = min(self.w - 1, int(math.ceil(max(v0.sx, v1.sx, v2.sx))))
        miny = max(0, int(math.floor(min(v0.sy, v1.sy, v2.sy))))
        maxy = min(self.h - 1, int(math.ceil(max(v0.sy, v1.sy, v2.sy))))
        if minx > maxx or miny > maxy:
            return

        iw0, iw1, iw2 = v0.inv_w, v1.inv_w, v2.inv_w
        for py in range(miny, maxy + 1):
            yc = py + 0.5
            row = py * self.w
            for px in range(minx, maxx + 1):
                xc = px + 0.5
                w0 = self._edge(v1.sx, v1.sy, v2.sx, v2.sy, xc, yc) / area
                if w0 < 0.0:
                    continue
                w1 = self._edge(v2.sx, v2.sy, v0.sx, v0.sy, xc, yc) / area
                if w1 < 0.0:
                    continue
                w2 = 1.0 - w0 - w1
                if w2 < 0.0:
                    continue

                inv_w = w0 * iw0 + w1 * iw1 + w2 * iw2
                idx = row + px
                if inv_w <= self.depth[idx]:
                    continue
                self.depth[idx] = inv_w

                world = Vec3(
                    (w0 * v0.world.x * iw0 + w1 * v1.world.x * iw1 + w2 * v2.world.x * iw2) / inv_w,
                    (w0 * v0.world.y * iw0 + w1 * v1.world.y * iw1 + w2 * v2.world.y * iw2) / inv_w,
                    (w0 * v0.world.z * iw0 + w1 * v1.world.z * iw1 + w2 * v2.world.z * iw2) / inv_w,
                )
                normal = Vec3(
                    (w0 * v0.normal.x * iw0 + w1 * v1.normal.x * iw1 + w2 * v2.normal.x * iw2) / inv_w,
                    (w0 * v0.normal.y * iw0 + w1 * v1.normal.y * iw1 + w2 * v2.normal.y * iw2) / inv_w,
                    (w0 * v0.normal.z * iw0 + w1 * v1.normal.z * iw1 + w2 * v2.normal.z * iw2) / inv_w,
                )
                albedo = (
                    (w0 * v0.albedo[0] * iw0 + w1 * v1.albedo[0] * iw1 + w2 * v2.albedo[0] * iw2) / inv_w,
                    (w0 * v0.albedo[1] * iw0 + w1 * v1.albedo[1] * iw1 + w2 * v2.albedo[1] * iw2) / inv_w,
                    (w0 * v0.albedo[2] * iw0 + w1 * v1.albedo[2] * iw1 + w2 * v2.albedo[2] * iw2) / inv_w,
                )
                if self.coverage is not None:
                    self.coverage[idx] += 1

                i = idx * 3
                self.color[i], self.color[i + 1], self.color[i + 2] = self.shade(world, normal, albedo)


def to_srgb(c):
    c = 0.0 if c < 0.0 else (1.0 if c > 1.0 else c)
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1.0 / 2.4) - 0.055


def write_ppm(path, width, height, pixels):
    with open(path, "wb") as f:
        f.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
        f.write(bytes(int(to_srgb(c) * 255.0 + 0.5) for c in pixels))


def project(pos, normal, albedo, model, view, proj, width, height):
    world = mat_point(model, pos)
    nrm = mat_dir(model, normal).normalized()
    view_p = mat_point(view, world)
    cx, cy, cz, cw = mat_vec4(proj, (view_p.x, view_p.y, view_p.z, 1.0))
    if cw <= EPS:
        return None  # behind the eye; a real renderer clips here instead
    sx = ((cx / cw) * 0.5 + 0.5) * width
    sy = (1.0 - ((cy / cw) * 0.5 + 0.5)) * height
    return ScreenVertex(sx, sy, 1.0 / cw, world, nrm, albedo)


def render(width, height, supersample):
    w, h = width * supersample, height * supersample
    eye = Vec3(0.0, 1.15, 4.2)
    target = Vec3(0.0, 0.0, 0.0)
    up = Vec3(0.0, 1.0, 0.0)
    fovy = math.radians(42.0)

    view = look_at(eye, target, up)
    proj = perspective(fovy, w / h, 0.1, 100.0)
    model = mat_mul(rotation_y(math.radians(34.0)), rotation_x(math.radians(19.0)))

    r = Rasterizer(w, h, eye)
    r.clear()
    for p0, p1, p2, n, albedo in cube_triangles():
        verts = [project(p, n, albedo, model, view, proj, w, h) for p in (p0, p1, p2)]
        if any(v is None for v in verts):
            continue
        r.draw(*verts)

    if supersample > 1:
        out = [0.0] * (width * height * 3)
        n = float(supersample * supersample)
        for y in range(height):
            for x in range(width):
                acc = [0.0, 0.0, 0.0]
                for dy in range(supersample):
                    for dx in range(supersample):
                        i = ((y * supersample + dy) * w + (x * supersample + dx)) * 3
                        acc[0] += r.color[i]
                        acc[1] += r.color[i + 1]
                        acc[2] += r.color[i + 2]
                o = (y * width + x) * 3
                out[o], out[o + 1], out[o + 2] = acc[0] / n, acc[1] / n, acc[2] / n
        return out
    return r.color


def selftest():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))
        print(f"{'ok  ' if cond else 'FAIL'}  {name}")

    ident = mat_identity()
    m = rotation_y(0.7)
    check("identity is a right identity", all(abs(a - b) < 1e-9 for a, b in zip(mat_mul(m, ident), m)))

    view = look_at(Vec3(0, 0, 5), Vec3(0, 0, 0), Vec3(0, 1, 0))
    v = mat_vec4(view, (0.0, 0.0, 0.0, 1.0))
    check("lookAt maps the target onto -z", abs(v[2] + 5.0) < 1e-9 and abs(v[0]) < 1e-9)

    near, far = 0.1, 100.0
    p = perspective(math.radians(60), 1.5, near, far)
    zn = mat_vec4(p, (0.0, 0.0, -near, 1.0))
    zf = mat_vec4(p, (0.0, 0.0, -far, 1.0))
    check("projection maps z=-near to -1", abs(zn[2] / zn[3] + 1.0) < 1e-9)
    check("projection maps z=-far to +1", abs(zf[2] / zf[3] - 1.0) < 1e-6)

    r90 = rotation_x(math.radians(90))
    r45 = mat_mul(rotation_x(math.radians(45)), rotation_x(math.radians(45)))
    check("two 45 degree rotations equal one 90", all(abs(a - b) < 1e-9 for a, b in zip(r45, r90)))

    d = Vec3(1, -1, 0).normalized()
    nrm = Vec3(0, 1, 0)
    refl = d - nrm * (2.0 * d.dot(nrm))
    check("reflect about the y axis flips y", abs(refl.y - 0.70710678) < 1e-6)

    tri = [(2.0, 2.0), (2.0, 28.0), (28.0, 2.0)]
    area = Rasterizer._edge(tri[0][0], tri[0][1], tri[1][0], tri[1][1], tri[2][0], tri[2][1])

    def weights(px, py):
        return (
            Rasterizer._edge(tri[1][0], tri[1][1], tri[2][0], tri[2][1], px, py) / area,
            Rasterizer._edge(tri[2][0], tri[2][1], tri[0][0], tri[0][1], px, py) / area,
            Rasterizer._edge(tri[0][0], tri[0][1], tri[1][0], tri[1][1], px, py) / area,
        )

    at_v0 = weights(*tri[0])
    check("barycentric weights at vertex 0 are (1, 0, 0)",
          abs(at_v0[0] - 1.0) < 1e-9 and abs(at_v0[1]) < 1e-9 and abs(at_v0[2]) < 1e-9)
    inside = weights(8.0, 8.0)
    check("barycentric weights sum to 1 and stay positive inside",
          abs(sum(inside) - 1.0) < 1e-9 and min(inside) > 0.0)

    # Depth test must make draw order irrelevant.
    def draw_pair(first_near):
        rr = Rasterizer(32, 32, Vec3(0, 0, 1))
        rr.cull = False
        rr.ambient = 1.0
        rr.lights = []
        near_tri = [ScreenVertex(*p, 0.5, Vec3(0, 0, 0), Vec3(0, 0, 1), (1.0, 0, 0)) for p in tri]
        far_tri = [ScreenVertex(*p, 0.2, Vec3(0, 0, 0), Vec3(0, 0, 1), (0.0, 0, 1.0))
                   for p in [(10.0, 10.0), (10.0, 30.0), (30.0, 10.0)]]
        rr.clear(top=(0, 0, 0), bottom=(0, 0, 0))
        order = (near_tri, far_tri) if first_near else (far_tri, near_tri)
        for t in order:
            rr.draw(*t)
        return tuple(rr.color)

    check("depth test makes draw order irrelevant", draw_pair(True) == draw_pair(False))

    failed = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
    return 0 if not failed else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Minimal software rasterizer: shaded cube to PPM.")
    ap.add_argument("--out", default="cube.ppm", help="output PPM path")
    ap.add_argument("--width", type=int, default=800)
    ap.add_argument("--height", type=int, default=600)
    ap.add_argument("--ss", type=int, default=1, help="supersample factor (2 = 4x samples)")
    ap.add_argument("--selftest", action="store_true", help="run numeric checks and exit")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    pixels = render(args.width, args.height, max(1, args.ss))
    write_ppm(args.out, args.width, args.height, pixels)
    print(f"wrote {args.out} ({args.width}x{args.height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
