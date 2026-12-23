"""Engrave the wolf cross from Foss in one colour, for the About page.

    python3 -I scripts/cross.py

Reads a photo of a silver one, downloads/cross.jpg, and writes public/cross.png,
480 dots tall, and public/cross-medium.png, 360. Like the arms (crest.py) it's
black ink on white paper, cut out along the edge. Its lines bend around the metal
and thicken where it's dark. The edge is traced by hand, because the silver is as
bright as the page behind it, and the foot, cut off in the photo, is drawn in.
public/cross-small.png is for the logo in the top bar, a mask like the arms' one,
but the same on every page. All are turned over from the photo, so the wolf's head
is at the bottom. Then run build_site.py. Needs Pillow.
"""

import site
import sys
from pathlib import Path

sys.path.append(site.getusersitepackages())
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crest import sheet  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CROP = (539, 238, 795, 726)      # the cross in the photo, with room for its foot
TOP, FOOT = 7, 478      # where it starts and ends in there
INK, WHITE, NONE = 0, 1, 2
SMALL = (72, 108)      # six times the size it's shown at

EDGE = """
125,8 133,9 141,13 147,19 152,26 157,33 160,40 161,49 160,58 161,68 166,77 170,86 172,95 171,104 171,112 173,119
177,125 179,131 178,136 171,139.5 163,142 159,148 156,154 153.5,162 152.5,172 152.5,185 156,189.5 162,191.5 165,196
166,201 163,206 158,209 155,212 154,222 153.5,240 153.5,258 154.5,270 156,285 157.5,298 162,306 170,314 179,323
184,324.5 190,323 195,319 199,315.5 204,315 210,318 217,321 223,321.5 229,317 236,312 239,308 242,302 245,302 246,312
246.5,335 246.5,352 246,362 243,364 240,361 236,359 231,353 225,350 218,351 215,358 214,366 209,370 204,368 199,363
194,359 189,356 181,359 172,365 163,371 157,378 154,386 152,395 151,405 151,413 154,418 160,420.5 163,425 161,430
156,433 152,437 150,441 151,446 154,451 156,455 159,458 160,463 164,465.5 168,468 168.5,472 166,475 150,477 131,477.5
112,477 97,475.5 94.5,472 96,469 102,466.5 108,464 109,458 111,455 113,451 115.5,446 116,440 112,434 106,431.5 101,428
101,423 105,420.5 112,419 113.5,412 113.5,403 111.5,393 107,385 100,376 92,368 83,361 75,356 68,353.5 63,355 58,359
55,364 51,366.5 47,364 43,361 35,362 27,364 20,366 17.5,372 15.5,376 12,376 10,371 8.5,362 8,345 8,325 8.5,314
10.5,307 14.5,303 18,309 22,316 27,321 34,323 40,321.5 44,319.5 51,319.5 56,322 60,327 66,329 73,327 81,323 90,317
99,311.5 106,305 109.5,299 110.5,290 112,280 112.5,268 113,255 112.5,240 112.5,225 111,214 106,210 101,208 99,203
100,197 104,193.5 109,190 113,186.5 113,175 112.5,165 110,158 105,152 100,145 95,138.5 88,139 82,142 78,142 75,137
73.5,133 77,129 83,125 89,118 91,112 91,105 89.5,98 91,88 93,78 96,68 100,61 100,54 98.5,50 96.5,46 97.5,40 100,34
101,27 105,19 111,12 118,9"""
HOLE = """
133,261.5 139,264 143,270 145.5,280 146.5,292 146,302 145,310 145,317 151,320 160,323 169,327 175,332 177,338
175.5,346 170,353 161,357 150,359 144,361 140,367 139.5,378 139.5,390 137,395 131,394 126,391 122,385 120.5,375
120.5,366 118,361 112,359.5 105,358 97,353 88,346 83,339 85,332 91,327 98,324 108,322.5 119,321 120,315 119,305
119,295 120,284 123,272 127,264.5"""


def curve(text, k):
    """A smooth line through the points, k times the size."""
    p = [tuple(float(v) for v in s.split(",")) for s in text.split()]
    out = []
    for i in range(len(p)):
        a, b, c, d = (p[(i + j) % len(p)] for j in (-1, 0, 1, 2))
        for t in (n / 8 for n in range(8)):
            out.append(tuple(
                k * 0.5 * (2 * b[n] + (c[n] - a[n]) * t + (2 * a[n] - 5 * b[n] + 4 * c[n] - d[n]) * t**2 + (3 * b[n] - a[n] - 3 * c[n] + d[n]) * t**3)
                - (TOP * k if n else 0) for n in (0, 1)))
    return out


EYES = {(103, 75.5): "95.5,84 96.5,77 102,71 110,69 110,73 105,79 99,84", (155, 76.5): "148,70 155,71 160.5,77 162,85 157,84.5 151,79.5 148,74"}
PUPIL = 2.2


def mend(photo):
    """The foot is a disc, edge on, like the ends of the arms. The eyes are clearer than in the photo."""
    for y in range(466, FOOT + 1):
        for x in range(92, 172):
            shine = abs(x - 131) / 37
            photo.putpixel((x, y), round(60 if y < 468 else (110 + 140 * shine) if y < 474 else 40 + 90 * shine))
    big = Image.new("L", (photo.width * 4, photo.height * 4))
    pen = ImageDraw.Draw(big)
    for eye in EYES.values():
        pen.polygon([(x, y + TOP * 4) for x, y in curve(eye, 4)], fill=255)
    lid = big.filter(ImageFilter.MaxFilter(9)).resize(photo.size, Image.BOX)
    photo.paste(25, (0, 0), lid)
    for x, y in EYES:
        pen.ellipse([(x - PUPIL) * 4, (y - PUPIL) * 4, (x + PUPIL) * 4, (y + PUPIL) * 4], fill=0)
    photo.paste(255, (0, 0), big.resize(photo.size, Image.BOX))
    return photo


def study(photo, h):
    """The shape of the cross, and the metal, at this height."""
    k = h / (FOOT - TOP)
    w = round(photo.width * k)
    big = Image.new("L", (w * 4, h * 4))
    pen = ImageDraw.Draw(big)
    pen.polygon(curve(EDGE, k * 4), fill=255)
    pen.polygon(curve(HOLE, k * 4), fill=0)
    return k, w, big.resize((w, h), Image.BOX), photo.crop((0, TOP, photo.width, FOOT)).resize((w, h), Image.LANCZOS)


def small(photo):
    """Only light and dark metal, with everything a little thicker and wider than it is."""
    _, _, shape, grey = study(photo, 480)
    shape = shape.filter(ImageFilter.MaxFilter(9))
    metal = grey.filter(ImageFilter.GaussianBlur(3)).point([round(255 * (0.15 + 0.85 * min(1, max(0, (v - 70) / 105)))) for v in range(256)])
    return sheet([ImageChops.multiply(shape, metal).crop(shape.getbbox()).resize(SMALL, Image.BOX).transpose(Image.ROTATE_180)])


def engrave(photo, h):
    k, w, shape, grey = study(photo, h)
    shape = shape.load()
    on = {(x, y) for y in range(h) for x in range(w) if shape[x, y] > 127}

    soft = grey.filter(ImageFilter.GaussianBlur(5 * k)).load()
    grey = grey.filter(ImageFilter.GaussianBlur(0.6)).load()

    # How far each dot is from the edge says how round the metal is there.
    deep, ring, n = {}, on, 0
    while ring:
        n += 1
        left = {(x, y) for x, y in ring if all(d in ring for d in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
        for d in ring - left:
            deep[d] = n
        ring = left

    def ink(x, y):
        v = min(255, max(0, grey[x, y] + (grey[x, y] - soft[x, y]) * 0.8)) / 255
        dark = 1 - v**1.3
        r = 20 * k
        rise = (1 - (1 - min(deep[x, y] / r, 1)) ** 2) ** 0.5 * r / 2
        line = abs(((y - rise) % 3) / 3 * 2 - 1)      # 0 in the middle of a line, 1 between two
        return dark > 0.1 + 0.82 * line

    inked = {d for d in on if ink(*d)}
    inked = {(x, y) for x, y in inked if any(d in inked for d in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}      # no stray dots
    art = Image.new("P", (w, h), NONE)
    art.putpalette([0, 0, 0, 255, 255, 255, 255, 255, 255])
    for y in range(h):
        for x in range(w):
            near = [(x + a, y + b) in on for b in (-1, 0, 1) for a in (-1, 0, 1)]
            if (x, y) in on:
                art.putpixel((x, y), INK if not all(near) or (x, y) in inked else WHITE)
            elif any(near):
                art.putpixel((x, y), WHITE)      # so the edge shows on a dark page
    return art.crop(art.point(lambda v: 0 if v == NONE else 255, "L").getbbox()).transpose(Image.ROTATE_180)


if __name__ == "__main__":
    photo = mend(Image.open(ROOT / "downloads/cross.jpg").convert("L").crop(CROP))
    for name, tall in {"cross": 480, "cross-medium": 360}.items():
        art = engrave(photo, tall)
        art.save(ROOT / f"public/{name}.png", bits=2, transparency=NONE, optimize=True)
        print(name, art.size)
    small(photo).save(ROOT / "public/cross-small.png", bits=4, transparency=bytes(range(0, 256, 17)), optimize=True)
