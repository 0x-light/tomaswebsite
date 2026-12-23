#!/usr/bin/env python3
"""Turns flags into one-colour engravings for /travels. macOS only (Quick Look).

    python3 scripts/build_flags.py <folder of 4x3 SVGs named pt.svg, fr.svg, ...>

Source: lipis/flag-icons (MIT), flags/4x3. Every SVG in the folder is converted.
Writes data/flags.json: a bitmap per flag, for scripts/travels.js to draw.

Colours become the patterns engravers used for them (the Petra Sancta system):
red upright lines, blue level lines, green slanted, orange slanted the other
way, yellow dots, black solid, white blank. Every area gets an outline, and
stars and emblems too small to hold a pattern are inked solid. The most
intricate emblems are drawn by hand in flag_crests.py.
"""

import base64
import colorsys
import json
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flag_crests import CRESTS, FROM_SCRATCH, crest, plain  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
W, H = 96, 72
SCALE = 640 / W
NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))


def pixels(svg, folder):
    """Quick Look draws the flag 640 wide, centred in a square."""
    subprocess.run(["qlmanage", "-t", "-s", "640", "-o", folder, str(svg)], check=True, capture_output=True)
    png, bmp = Path(folder) / (svg.name + ".png"), Path(folder) / (svg.stem + ".bmp")
    subprocess.run(["sips", "-s", "format", "bmp", str(png), "--out", str(bmp)], check=True, capture_output=True)
    raw = bmp.read_bytes()
    start, = struct.unpack_from("<I", raw, 10)
    w, h, _, bits = struct.unpack_from("<iiHH", raw, 18)
    assert (w, abs(h)) == (640, 640), (svg, w, h)
    step, stride = bits // 8, (w * bits // 8 + 3) // 4 * 4

    def at(x, y):
        y += 80
        o = start + (y if h < 0 else 639 - y) * stride + x * step
        return raw[o + 2], raw[o + 1], raw[o]
    return at


def letter(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    h *= 360
    if v < 0.22:
        return "k"
    if s < 0.2:
        return "w" if v > 0.6 else "k"
    if h < 16 or h >= 330:
        return "r"
    if h < 38:
        return "o"
    if h < 70:
        return "y"
    if h < 172:
        return "g"
    if h < 215 and v > 0.6:
        return "s"  # sky blue
    return "b"


def letters(at):
    """One colour letter per cell. Blended edge pixels snap to a real colour."""
    samples = [[
        at(int((x + i) * SCALE), int((y + j) * SCALE)) for i in (0.2, 0.5, 0.8) for j in (0.2, 0.5, 0.8)
    ] for y in range(H) for x in range(W)]
    counts = Counter(p for cell in samples for p in cell)
    palette = [c for c, n in counts.items() if n > W * H * 9 * 0.0015] or [counts.most_common(1)[0][0]]
    snapped = {p: letter(min(palette, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, p)))) for p in counts}
    return [Counter(snapped[p] for p in cell).most_common(1)[0][0] for cell in samples]


def regions(grid):
    """Connected areas of one colour, as sets of (x, y)."""
    seen = set()
    for start in range(W * H):
        first = (start % W, start // W)
        if first in seen:
            continue
        area, todo = {first}, [first]
        while todo:
            x, y = todo.pop()
            for dx, dy in NEAR:
                n = (x + dx, y + dy)
                if n not in area and 0 <= n[0] < W and 0 <= n[1] < H and grid[n[1] * W + n[0]] == grid[start]:
                    area.add(n)
                    todo.append(n)
        seen |= area
        yield grid[start], area


def depth(area):
    """How many times the area can be peeled before nothing is left."""
    n = 0
    while area:
        area = {(x, y) for x, y in area if all((x + dx, y + dy) in area for dx, dy in NEAR)}
        n += 1
    return n


def pattern(k, x, y):
    return {
        "r": x % 3 == 1,
        "b": y % 3 == 1,
        "s": y % 4 == 1 and (x + y // 4 * 3) % 6 < 4,
        "g": (x + y) % 4 == 0,
        "o": (x - y) % 4 == 0,
        "y": y % 2 == 0 and (x + y) % 4 == 0,
        "k": True,
        "w": False,
    }[k]


def engrave(grid):
    ink = [pattern(k, i % W, i // W) for i, k in enumerate(grid)]
    emblems = []
    for k, area in regions(grid):
        xs, ys = [x for x, _ in area], [y for _, y in area]
        small = max(max(xs) - min(xs), max(ys) - min(ys)) < W * 0.5
        edge = min(xs) == 0 or min(ys) == 0 or max(xs) == W - 1 or max(ys) == H - 1
        if k == "k" or edge or not small or (len(area) > 150 and depth(area) > 3):
            continue
        # The blue wedges of a small Union Jack aren't emblems. India's wheel is.
        if k == "b" and depth(area) > 2:
            continue
        emblems.append((k, area))
    done = set().union(*(area for _, area in emblems)) if emblems else set()
    for k, area in emblems:
        around = [
            (x + dx, y + dy) for x, y in area for dx, dy in NEAR if (x + dx, y + dy) not in area
        ]
        # On black, and for the white inside an emblem, blank is what shows.
        on_black = sum(grid[y * W + x] == "k" for x, y in around) * 2 > len(around)
        inside = k == "w" and sum(n in done for n in around) * 2 > len(around)
        for x, y in area:
            ink[y * W + x] = not (on_black or inside)
    outline = set()
    # Outlines, and a clear margin around anything solid so it stands out.
    for y in range(H):
        for x in range(W):
            if (x, y) in done or grid[y * W + x] == "k":
                continue
            near = [(x + dx, y + dy) for dx, dy in NEAR if 0 <= x + dx < W and 0 <= y + dy < H]
            if any(n in done for n in near):
                ink[y * W + x] = False
            elif any(grid[b * W + a] != grid[y * W + x] for a, b in near if a > x or b > y):
                ink[y * W + x] = True
                outline.add((x, y))
    # A pattern line right beside an outline would read as one thick line.
    for y in range(H):
        for x in range(W):
            k = grid[y * W + x]
            beside = {"r": ((1, 0), (-1, 0)), "b": ((0, 1), (0, -1)), "s": ((0, 1), (0, -1))}.get(k, ())
            if (x, y) not in outline and (x, y) not in done and any((x + dx, y + dy) in outline for dx, dy in beside):
                ink[y * W + x] = False
    return ink


def convert(source):
    if source in FROM_SCRATCH:
        code, grid = source, "w" * (W * H)
    else:
        code = source.stem.upper()
        with tempfile.TemporaryDirectory() as tmp:
            grid = letters(pixels(source, tmp))
    if code in CRESTS:
        grid = [plain(code, i % W, i // W, k) for i, k in enumerate(grid)]
    ink = engrave(grid)
    if code in CRESTS:
        for (x, y), on in crest(code).items():
            if 0 <= x < W and 0 <= y < H:
                ink[y * W + x] = on
    data = bytes(sum(ink[i + b] << (7 - b) for b in range(8)) for i in range(0, W * H, 8))
    return code, base64.b64encode(data).decode()


def main(folder):
    with ThreadPoolExecutor(6) as pool:
        flags = dict(pool.map(convert, sorted(Path(folder).glob("*.svg")) + FROM_SCRATCH))
    out = ROOT / "data/flags.json"
    out.write_text(json.dumps({"w": W, "h": H, "flags": flags}, separators=(",", ":")))
    print("wrote", out.relative_to(ROOT), len(flags), "flags,", out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
