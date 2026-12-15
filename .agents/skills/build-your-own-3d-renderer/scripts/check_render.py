#!/usr/bin/env python3
"""Validate a rendered image so "it looks fine" becomes a pass/fail signal.

Reads PPM (P6 binary or P3 ASCII) and reports structural facts a renderer must satisfy:
dimensions, distinct colors, luminance spread, background coverage, and the bounding box
of drawn content. Exits non-zero when the image is blank or the wrong size, which is what
makes it usable as a checkpoint in a build script.

    python3 check_render.py cube.ppm
    python3 check_render.py cube.ppm --expect-size 800x600 --min-colors 64
    python3 check_render.py cube.ppm --save-png cube.png --json

Checks a rasterizer or raytracer milestone can assert on:
    --expect-size    exact WxH
    --min-colors     distinct RGB triples (a blank fill has 1)
    --min-coverage   fraction of pixels differing from the background
    --expect-bbox    content must touch these image borders: x0,y0,x1,y1 as 0/1 flags
    --allow-blank    accept a flat image (framebuffer-only milestones)
    --background     explicit R,G,B; default is every color found on the border

Exit codes: 0 all checks passed, 1 a check failed, 2 the file could not be read.
"""

import argparse
import json
import struct
import sys
import zlib
from collections import Counter


def read_ppm(path):
    with open(path, "rb") as f:
        data = f.read()

    pos = 0
    n = len(data)

    def next_token():
        nonlocal pos
        while pos < n:
            c = data[pos:pos + 1]
            if c.isspace():
                pos += 1
            elif c == b"#":
                while pos < n and data[pos:pos + 1] not in (b"\n", b"\r"):
                    pos += 1
            else:
                break
        start = pos
        while pos < n and not data[pos:pos + 1].isspace():
            pos += 1
        return data[start:pos]

    magic = next_token()
    if magic not in (b"P6", b"P3"):
        raise ValueError(f"unsupported magic {magic!r}; expected P6 or P3")

    width = int(next_token())
    height = int(next_token())
    maxval = int(next_token())
    if width <= 0 or height <= 0:
        raise ValueError(f"invalid dimensions {width}x{height}")

    count = width * height
    if magic == b"P6":
        pos += 1  # exactly one whitespace byte before the raster
        if maxval < 256:
            raw = data[pos:pos + count * 3]
            if len(raw) < count * 3:
                raise ValueError("truncated raster")
            pixels = [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, count * 3, 3)]
        else:
            raw = data[pos:pos + count * 6]
            if len(raw) < count * 6:
                raise ValueError("truncated 16-bit raster")
            pixels = []
            for i in range(0, count * 6, 6):
                pixels.append(tuple(
                    (raw[i + 2 * k] << 8 | raw[i + 2 * k + 1]) * 255 // maxval for k in range(3)
                ))
    else:
        values = [int(t) for t in data[pos:].split()]
        if len(values) < count * 3:
            raise ValueError("truncated ASCII raster")
        pixels = [tuple(values[i:i + 3]) for i in range(0, count * 3, 3)]

    if maxval not in (255, 0):
        if maxval < 255:
            pixels = [tuple(min(255, c * 255 // maxval) for c in px) for px in pixels]

    return width, height, pixels


def analyse(width, height, pixels, background=None):
    """Locate drawn content against an inferred background.

    Background is inferred from the image border, which covers flat fills and
    vertical/horizontal gradients alike. If that leaves essentially no content,
    the content itself must be touching the border, so fall back to the single
    dominant color. Pass an explicit color to bypass inference entirely.
    """
    counts = Counter(pixels)
    total = width * height
    dominant, dominant_count = counts.most_common(1)[0]

    def measure(bg_colors):
        minx, miny, maxx, maxy = width, height, -1, -1
        content = 0
        for idx, px in enumerate(pixels):
            if px in bg_colors:
                continue
            content += 1
            x, y = idx % width, idx // width
            if x < minx:
                minx = x
            if x > maxx:
                maxx = x
            if y < miny:
                miny = y
            if y > maxy:
                maxy = y
        bbox = [minx, miny, maxx, maxy] if content else None
        return content, bbox

    if background is not None:
        source = "explicit"
        bg = {background}
        content, bbox = measure(bg)
    else:
        bg = set()
        for x in range(width):
            bg.add(pixels[x])
            bg.add(pixels[(height - 1) * width + x])
        for y in range(height):
            bg.add(pixels[y * width])
            bg.add(pixels[y * width + width - 1])
        source = "border"
        content, bbox = measure(bg)
        if content / total < 0.005 and len(counts) > 1:
            source = "dominant-fallback"
            bg = {dominant}
            content, bbox = measure(bg)

    lumas = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in pixels]
    mean = sum(lumas) / total
    var = sum((x - mean) ** 2 for x in lumas) / total

    return {
        "width": width,
        "height": height,
        "pixels": total,
        "distinct_colors": len(counts),
        "dominant_rgb": list(dominant),
        "dominant_fraction": round(dominant_count / total, 4),
        "background_source": source,
        "background_colors": len(bg),
        "background_fraction": round((total - content) / total, 4),
        "content_fraction": round(content / total, 4),
        "mean_luminance": round(mean, 2),
        "luminance_stddev": round(var ** 0.5, 2),
        "content_bbox": bbox,
        "blank": len(counts) == 1,
    }


def write_png(path, width, height, pixels):
    """Dependency-free PNG writer: zlib + a single RGB, filter-0 scanline stream."""
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        row = pixels[y * width:(y + 1) * width]
        for px in row:
            raw.extend(px)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", ihdr))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        f.write(chunk(b"IEND", b""))


def save_png(pixels, width, height, path):
    try:
        from PIL import Image
    except ImportError:
        write_png(path, width, height, pixels)
        return f"wrote {path}"
    img = Image.new("RGB", (width, height))
    img.putdata(pixels)
    img.save(path)
    return f"wrote {path}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate a PPM render.")
    ap.add_argument("image", help="PPM file (P6 or P3)")
    ap.add_argument("--expect-size", help="required dimensions, e.g. 800x600")
    ap.add_argument("--min-colors", type=int, default=2, help="minimum distinct colors")
    ap.add_argument("--min-coverage", type=float, default=0.0,
                    help="minimum fraction of non-background pixels")
    ap.add_argument("--allow-blank", action="store_true",
                    help="accept a single flat color (use when testing the framebuffer "
                         "path before any geometry is drawn)")
    ap.add_argument("--expect-bbox", help="comma list x0,y0,x1,y1 of 0/1 border flags")
    ap.add_argument("--background", help="explicit background color as R,G,B; default is "
                                          "whatever appears on the image border")
    ap.add_argument("--save-png", help="also write a PNG preview")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    background = None
    if args.background:
        try:
            parts = [int(v) for v in args.background.split(",")]
            if len(parts) != 3 or any(not 0 <= v <= 255 for v in parts):
                raise ValueError
            background = tuple(parts)
        except ValueError:
            print("error: --background needs three values 0-255, e.g. 12,14,20", file=sys.stderr)
            return 2

    try:
        width, height, pixels = read_ppm(args.image)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    stats = analyse(width, height, pixels, background)
    failures = []

    if stats["blank"] and not args.allow_blank:
        failures.append("image is a single flat color (renderer produced no geometry)")

    if args.expect_size:
        want = args.expect_size.lower().split("x")
        if len(want) != 2:
            failures.append(f"--expect-size not in WxH form: {args.expect_size}")
        elif (int(want[0]), int(want[1])) != (width, height):
            failures.append(f"size is {width}x{height}, expected {args.expect_size}")

    if stats["distinct_colors"] < args.min_colors:
        failures.append(
            f"{stats['distinct_colors']} distinct colors, need at least {args.min_colors}"
        )

    if stats["content_fraction"] < args.min_coverage:
        failures.append(
            f"content covers {stats['content_fraction']:.1%}, need at least {args.min_coverage:.1%}"
        )

    if args.expect_bbox:
        flags = [f.strip() == "1" for f in args.expect_bbox.split(",")]
        if len(flags) != 4:
            failures.append("--expect-bbox needs four comma-separated flags")
        else:
            bbox = stats["content_bbox"]
            if bbox is None:
                # No content at all: nothing can touch a border, so only "must reach"
                # expectations can fail.
                for want_touch, name in zip(flags, ["left", "top", "right", "bottom"]):
                    if want_touch:
                        failures.append(f"no content at all, but it should reach the {name} border")
            else:
                minx, miny, maxx, maxy = bbox
                actual = [minx <= 0, miny <= 0, maxx >= width - 1, maxy >= height - 1]
                names = ["left", "top", "right", "bottom"]
                for want_touch, got_touch, name in zip(flags, actual, names):
                    if want_touch and not got_touch:
                        failures.append(f"content does not reach the {name} border")
                    if not want_touch and got_touch:
                        failures.append(f"content unexpectedly reaches the {name} border")

    if args.json:
        stats["failures"] = failures
        stats["passed"] = not failures
        print(json.dumps(stats, indent=2))
    else:
        print(f"file      {args.image}")
        print(f"size      {stats['width']}x{stats['height']}")
        print(f"colors   {stats['distinct_colors']} "
              f"(dominant {tuple(stats['dominant_rgb'])} at {stats['dominant_fraction']:.1%})")
        print(f"background {stats['background_colors']} color(s) [{stats['background_source']}], "
              f"{stats['background_fraction']:.1%} of pixels")
        print(f"content   {stats['content_fraction']:.1%}, bbox {stats['content_bbox']}")
        print(f"luminance mean {stats['mean_luminance']}, stddev {stats['luminance_stddev']}")
        for f in failures:
            print(f"FAIL  {f}")
        print("PASS" if not failures else f"{len(failures)} check(s) failed")

    if args.save_png:
        print(save_png(pixels, width, height, args.save_png))

    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
