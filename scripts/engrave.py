"""Engrave book covers in one colour, for /library.

    python3 -I scripts/engrave.py             every cover in downloads/covers
    python3 -I scripts/engrave.py slug slug   only these

Each picture in downloads/covers is named after its book's slug. This writes
three sizes to public/covers, just as scripts/cover-picker.html does. Then add
the book to data/covers.json and run build_site.py. Needs Pillow.
"""

import colorsys
import site
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.append(site.getusersitepackages())
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIZES = {"": 4, "-medium": 2, "-small": 1}  # times 120 dots tall


def rule(h, s, v, x, y):
    """The threshold's direction, by colour: red upright, blue level, green and orange slanted, yellow dotted."""
    if s < 0.25 or v < 0.15:
        return 0
    if h < 18 or h >= 330:
        return 1 if x % 3 == 1 else -0.5
    if h < 42:
        return 1 if (x - y) % 4 == 0 else -0.33
    if h < 70:
        return 1 if y % 2 == 0 and x % 4 == (0 if y % 4 == 0 else 2) else -0.14
    if h < 165:
        return 1 if (x + y) % 4 == 0 else -0.33
    if h < 270:
        return 1 if y % 3 == 1 else -0.5
    return 1 if (x + y) % 3 == 0 else -0.5


def engrave(img, times):
    k = min(120 / img.width, 120 / img.height)
    w, h = round(img.width * k) * times, round(img.height * k) * times
    px = list(img.resize((w, h), Image.LANCZOS).getdata())
    lum = [(r * 0.3 + g * 0.59 + b * 0.11) / 255 for r, g, b in px]
    ranked = sorted(lum)
    lo = ranked[int(w * h * 0.02)]
    hi = max(ranked[int(w * h * 0.98)], lo + 0.15)
    lum = [max(0, min(1, (v - lo) / (hi - lo))) for v in lum]
    err = []
    for y in range(h):
        for x in range(w):
            near = [v for b in range(max(0, y - 1), min(h, y + 2)) for v in lum[b * w + max(0, x - 1) : b * w + min(w, x + 2)]]
            v = lum[y * w + x]
            err.append(max(0, min(1, v + (v - sum(near) / len(near)) * 1.1)))
    out = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            hue, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in px[i]))
            paper = err[i] > 0.5 + 0.42 * rule(hue * 360, s, v, x, y)
            e = max(-0.6, min(0.6, err[i] - paper))
            if x + 1 < w:
                err[i + 1] += e * 0.4375
            if y + 1 < h:
                if x:
                    err[i + w - 1] += e * 0.1875
                err[i + w] += e * 0.3125
                if x + 1 < w:
                    err[i + w + 1] += e * 0.0625
            out[i] = 0 if paper else 1
    art = Image.frombytes("P", (w, h), bytes(out))
    art.putpalette([0, 0, 0, 0, 0, 0])
    return art


def cover(path):
    img = Image.open(path).convert("RGBA")
    img = Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("RGB")
    for name, times in SIZES.items():
        engrave(img, times).save(ROOT / f"public/covers/{path.stem}{name}.png", bits=1, transparency=0, optimize=True)
    return path.stem


if __name__ == "__main__":
    wanted = sys.argv[1:]
    paths = sorted(p for p in (ROOT / "downloads/covers").iterdir() if p.suffix in (".jpg", ".png") and (not wanted or p.stem in wanted))
    with ProcessPoolExecutor(6) as pool:
        print(len(list(pool.map(cover, paths))), "covers engraved")
