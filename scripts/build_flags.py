#!/usr/bin/env python3
"""Turns flags into one-colour engravings for /travels. macOS only (Quick Look).

    python3 scripts/build_flags.py <folder of 4x3 SVGs named pt.svg, fr.svg, ...>

Source: lipis/flag-icons (MIT), flags/4x3. Every SVG in the folder is converted.
Writes data/flags.json, a bitmap per flag, for scripts/travels.js to draw, and
public/flags.png, small ones for the table, in order of code.

Colours become the patterns engravers used for them (the Petra Sancta system):
red upright lines, blue level lines, green slanted, orange slanted the other
way, yellow dots, black solid, white blank. Every area gets an outline, and
stars and emblems too small to hold a pattern are inked solid. Coats of arms
and the like, listed in flag_crests.py, are engraved from the artwork itself;
the Vatican's is redrawn there. The small ones have no room for patterns, so
there each colour is a shade.
"""

import base64
import colorsys
import json
import struct
import subprocess
import sys
import tempfile
import zlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flag_crests import ART, DRAWN, FROM_SCRATCH  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
W, H = 192, 144
SMALL = (16, 12)
UNIT = W / 96
SIDE = 1280
SCALE = SIDE / W
NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))


def pixels(svg, folder):
    """Quick Look draws the flag SIDE wide, centred in a square."""
    subprocess.run(["qlmanage", "-t", "-s", str(SIDE), "-o", folder, str(svg)], check=True, capture_output=True)
    png, bmp = Path(folder) / (svg.name + ".png"), Path(folder) / (svg.stem + ".bmp")
    subprocess.run(["sips", "-s", "format", "bmp", str(png), "--out", str(bmp)], check=True, capture_output=True)
    raw = bmp.read_bytes()
    start, = struct.unpack_from("<I", raw, 10)
    w, h, _, bits = struct.unpack_from("<iiHH", raw, 18)
    assert (w, abs(h)) == (SIDE, SIDE), (svg, w, h)
    step, stride = bits // 8, (w * bits // 8 + 3) // 4 * 4

    def at(x, y):
        y += SIDE // 8
        o = start + (y if h < 0 else SIDE - 1 - y) * stride + x * step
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


def shades(grid):
    """How dark each colour is on a small flag, from 0 to 1. The main ones are spread
    evenly, the darkest first, so that neighbours always stand apart."""
    n = Counter(grid)
    main = [k for k in "kbgrsoyw" if n[k] > len(grid) * 0.03]
    if len(main) == 1:
        shade = {main[0]: 0.5}
    else:
        shade = {k: 1 - i / (len(main) - 1) for i, k in enumerate(main)}
        if len(main) == 2 and main[1] not in "yw":
            shade[main[1]] = 0.4
    for k in "kbgrs":
        shade.setdefault(k, 1)
    for k in "oyw":
        shade.setdefault(k, 0.5 if "w" in main else 0)
    return shade


def small(grid):
    """The flag in whole dots, for screens with one, two and three to the pixel."""
    shade, sizes = shades(grid), []
    for k in (1, 2, 3):
        cw, ch = W // (SMALL[0] * k), H // (SMALL[1] * k)
        sizes.append([[
            shade[Counter(grid[(y * ch + j) * W + x * cw + i] for i in range(cw) for j in range(ch)).most_common(1)[0][0]]
            for x in range(SMALL[0] * k)] for y in range(SMALL[1] * k)])
    return sizes


def save_small(path, flags):
    """One grey PNG: a row for each flag, its three sizes side by side. White is paper."""
    lines = b""
    for sizes in flags:
        for y in range(SMALL[1] * 3):
            row = [v for size in sizes for v in (size[y] if y < len(size) else [0] * len(size[0]))]
            lines += b"\0" + bytes(round(255 * (1 - v)) for v in row)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    size = struct.pack(">IIBBBBB", SMALL[0] * 6, SMALL[1] * 3 * len(flags), 8, 0, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", size) + chunk(b"IDAT", zlib.compress(lines, 9)) + chunk(b"IEND", b""))
    print("wrote", path.relative_to(ROOT), path.stat().st_size, "bytes")


def engrave(grid, corner_flag=False):
    ink = [pattern(k, i % W, i // W) for i, k in enumerate(grid)]
    emblems = []
    for k, area in regions(grid):
        xs, ys = [x for x, _ in area], [y for _, y in area]
        small = max(max(xs) - min(xs), max(ys) - min(ys)) < W * 0.5
        edge = min(xs) == 0 or min(ys) == 0 or max(xs) == W - 1 or max(ys) == H - 1
        # Nothing in the corner Union Jacks is an emblem either.
        if corner_flag and max(xs) <= W // 2 + 1 and max(ys) <= H // 2 + 1:
            continue
        # Bigger stars and crescents, always white or yellow, are still solid.
        if k in "wy" and small and not edge and depth(area) <= 6 * UNIT:
            emblems.append((k, area))
            continue
        if k == "k" or edge or not small or (len(area) > 150 * UNIT ** 2 and depth(area) > 3 * UNIT):
            continue
        # The blue wedges of a small Union Jack aren't emblems. India's wheel is.
        if k == "b" and depth(area) > 2 * UNIT:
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


def flood(starts, inside):
    seen, todo = set(starts), list(starts)
    while todo:
        x, y = todo.pop()
        for dx, dy in NEAR:
            n = (x + dx, y + dy)
            if n not in seen and n in inside:
                seen.add(n)
                todo.append(n)
    return seen


def find_art(code, at):
    """The cells an emblem covers, and the average colour of each."""
    (x0, y0, x1, y1), behind = ART[code]
    box = {(x, y) for y in range(int(y0 * UNIT), int(y1 * UNIT)) for x in range(int(x0 * UNIT), int(x1 * UNIT))}
    steps = [(i + 0.5) / 5 for i in range(5)]
    colour = {
        (x, y): [sum(v) / 25 for v in zip(*(at(int((x + i) * SCALE), int((y + j) * SCALE)) for i in steps for j in steps))]
        for x, y in box
    }
    # The exact colours behind it, taken from the most common of each kind.
    counts = Counter(tuple(round(v) for v in c) for c in colour.values())
    grounds = [next(c for c, _ in counts.most_common() if letter(c) == k) for k in behind]
    ground = {n for n, c in colour.items() if any(sum((a - b) ** 2 for a, b in zip(c, g)) < 900 for g in grounds)}
    if code == "PT":      # the seam where green meets red
        ground |= {n for n, c in colour.items() if abs(n[0] + 0.5 - 38.4 * UNIT) < 2 and c[2] < 12 and abs(c[1] - (255 - c[0]) * 0.4) < 12}
    # What the ground can't reach is the emblem; holes in it belong to it.
    rim = {n for n in ground if any((n[0] + dx, n[1] + dy) not in box for dx, dy in NEAR)}
    rest, art = box - flood(rim, ground), set()
    while rest:
        part = flood([next(iter(rest))], rest)
        rest -= part
        # Anything running off the edge is a stripe or a border, not the emblem.
        if len(part) > 6 and all((x + dx, y + dy) in box for x, y in part for dx, dy in NEAR):
            art |= part
    return art, colour


def engrave_art(ink, art, colour):
    """Tones by error diffusion, like the book covers, in a clear margin."""
    luma = {n: (c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11) / 255 for n, c in colour.items() if n in art}
    ranked = sorted(luma.values())
    lo, hi = ranked[len(ranked) // 50], ranked[-1 - len(ranked) // 50]
    span = max(hi - lo, 0.2)
    tone = {n: max(0, min(1, (v - lo) / span)) for n, v in luma.items()}
    around = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    sharp = {}
    for (x, y), v in tone.items():
        near = [tone[n] for n in ((x + dx, y + dy) for dx, dy in around) if n in tone]
        sharp[x, y] = v + (v - sum(near) / len(near)) * 1.2
    for x, y in art:
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if (x + dx, y + dy) not in art and 0 <= x + dx < W and 0 <= y + dy < H:
                    ink[(y + dy) * W + x + dx] = False
    for x, y in sorted(art, key=lambda n: (n[1], n[0])):
        if any((x + dx, y + dy) not in art for dx, dy in NEAR):
            ink[y * W + x] = True      # a line round the outside
            continue
        v = sharp[x, y]
        blank = v > 0.5
        ink[y * W + x] = not blank
        e = max(-0.5, min(0.5, v - blank))
        for dx, dy, share in ((1, 0, 7), (-1, 1, 3), (0, 1, 5), (1, 1, 1)):
            if (x + dx, y + dy) in sharp:
                sharp[x + dx, y + dy] += e * share / 16


def convert(source):
    if source in FROM_SCRATCH:
        code, art = source, None
        grid = [FROM_SCRATCH[code]((i % W + 0.5) / UNIT, (i // W + 0.5) / UNIT) for i in range(W * H)]
    else:
        code = source.stem.upper()
        with tempfile.TemporaryDirectory() as tmp:
            at = pixels(source, tmp)
        grid = letters(at)
        art = find_art(code, at) if code in ART else None
    drawn = DRAWN[code]() if code in DRAWN else {}
    tiny = small(grid if not drawn else [
        "k" if drawn.get((i % W, i // W)) else "y" if i % W < W // 2 else "w" for i in range(W * H)])
    if art:
        # Lay the ground over it first, so nothing of it is engraved twice.
        behind = ART[code][1]
        for x, y in sorted(art[0]):
            grid[y * W + x] = behind[0]
        if code == "PT":
            for x, y in art[0]:
                grid[y * W + x] = "g" if x < 38.4 * UNIT else "r"
    if code in DRAWN:      # the bare flag, with the drawing laid over it
        grid = ["y" if i % W < W // 2 else "w" for i in range(W * H)]
    ink = engrave(grid, code in ("AU", "FJ", "NZ"))
    if art:
        engrave_art(ink, *art)
    for (x, y), on in drawn.items():
        ink[y * W + x] = on
    data = bytes(sum(ink[i + b] << (7 - b) for b in range(8)) for i in range(0, W * H, 8))
    return code, (base64.b64encode(data).decode(), tiny)


def main(folder):
    with ProcessPoolExecutor(6) as pool:
        made = dict(pool.map(convert, sorted(Path(folder).glob("*.svg")) + list(FROM_SCRATCH)))
    flags = {code: data for code, (data, _) in made.items()}
    save_small(ROOT / "public/flags.png", [made[code][1] for code in sorted(made)])
    out = ROOT / "data/flags.json"
    out.write_text(json.dumps({"w": W, "h": H, "flags": flags}, separators=(",", ":")))
    print("wrote", out.relative_to(ROOT), len(flags), "flags,", out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
