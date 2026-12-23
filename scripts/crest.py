"""Engrave the Palmeirim arms in one colour, for the About page.

    python3 -I scripts/crest.py

Reads a photo of them, downloads/crest.jpg, and writes public/crest.png, 480
dots tall, and public/crest-medium.png, 360. Colours become the lines heralds
print them with: red upright, blue level, green slanted, gold dotted. Unlike the
covers these have three colours, black ink on white paper cut out along the
edge, so they stand on any page. public/crest-small.png is for the logo in the top
bar, where lines don't fit: there each colour is a shade of grey, as on the small
flags. It's a mask, for the text's colour to show through, and holds two: one for
dark pages on the left, one for light pages on the right.
Then run build_site.py. Needs Pillow.
"""

import colorsys
import site
import sys
from collections import deque
from pathlib import Path

sys.path.append(site.getusersitepackages())
from PIL import Image, ImageChops, ImageFilter, ImageOps  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CROP, PAPER = (40, 108, 596, 1200), (221, 212, 207)      # the arms in the photo, and its white
INK, WHITE, NONE = 0, 1, 2
SMALL, LEAVES = (66, 108), 42      # six times the size it's shown at, and how much of that is above the shield
SHADE = {"blue": 1, "green": 1, "red": 0.85, "gold": 0.06, "white": 0}


def tincture(colour):
    h, s, _ = colorsys.rgb_to_hsv(*(c / 255 for c in colour))
    h *= 360
    return "white" if s < 0.2 else "red" if h < 27 or h >= 330 else "gold" if h < 62 else "green" if h < 165 else "blue"


def part(x, y):
    """Above the shield, on its border or in its field, with the arms 480 tall."""
    if y < 245:
        return "above"
    dx = (x - 118.5) / 76
    return "field" if y >= 278 and abs(dx) < 1 and (y < 375 or dx**2 + ((y - 375) / 72) ** 2 < 1) else "border"


def study(photo, h):
    """What's at each dot: which part, what colour, how light, and whether it's just the page."""
    w = round(photo.width * h / photo.height)

    def around(x, y):
        return [(a, b) for b in range(max(0, y - 1), min(h, y + 2)) for a in range(max(0, x - 1), min(w, x + 2))]

    def blurred(r):
        return photo.filter(ImageFilter.GaussianBlur(r)).resize((w, h), Image.LANCZOS).load()

    wide, close = blurred(2.2), blurred(1.3)
    sharp = photo.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 130, 0)).load()
    dots = [(x, y) for y in range(h) for x in range(w)]
    where = {(x, y): part(x * 480 / h, y * 480 / h) for x, y in dots}
    kind = {d: tincture((wide if where[d] == "above" else close)[d]) for d in dots}
    light = {d: max(sharp[d]) / 255 for d in dots}

    # The page around the arms is pale, and joined to the edge. So are specks on it.
    def flood(start, inside):
        seen, queue = set(), deque(start)
        while queue:
            d = queue.popleft()
            if d in seen or d not in where or not inside(d):
                continue
            seen.add(d)
            x, y = d
            queue.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])
        return seen

    edge = [d for d in dots if d[0] in (0, w - 1) or d[1] in (0, h - 1)]
    page = flood(edge, lambda d: (kind[d] == "white" and light[d] > 0.72) or (where[d] == "above" and light[d] > 0.9))
    left = set(dots) - page
    while left:
        piece = flood([next(iter(left))], left.__contains__)
        left -= piece
        if len(piece) < 60:
            page |= piece
    return w, dots, around, where, kind, light, page


def small(photo):
    """The leaves are only a shape. The shield has shades, and gets a taller share than it should."""
    w, dots, _, where, kind, light, page = study(photo, 480)
    outside = Image.new("L", (w, 480))
    outside.putdata([255 if d in page else 0 for d in dots])
    edge = outside.filter(ImageFilter.MaxFilter(21)).load()      # a firmer line round the shield
    art = Image.new("LA", (w, 480))
    art.putdata([
        (0, 0) if d in page else (0, 255) if where[d] == "above" else
        (255 - round(255 * (1 if light[d] < 0.42 or edge[d] else 0.25 if where[d] == "border" and kind[d] == "red" else SHADE[kind[d]])), 255)
        for d in dots
    ])
    top, out = 238, Image.new("LA", SMALL)
    out.paste(art.crop((0, 0, w, top)).resize((SMALL[0], LEAVES), Image.BOX), (0, 0))
    out.paste(art.crop((6, top, w - 12, 480)).resize((SMALL[0], SMALL[1] - LEAVES), Image.BOX), (0, LEAVES))
    paper, solid = out.split()
    leaves = solid.crop((0, 0, SMALL[0], LEAVES))
    masks = []
    for shade in (paper, ImageOps.invert(paper)):
        mask = ImageChops.multiply(shade, solid)
        mask.paste(leaves, (0, 0))
        masks.append(mask)
    return sheet(masks)


def sheet(masks):
    """Masks side by side. A handful of steps between clear and solid is plenty, and small."""
    out = Image.new("P", (sum(m.width for m in masks), masks[0].height))
    out.putpalette([0, 0, 0] * 16)
    x = 0
    for mask in masks:
        steps = mask.point([round(v / 17) for v in range(256)], "P")
        out.paste(steps, (x, 0))
        x += mask.width
    return out


def engrave(photo, h):
    w, dots, around, where, kind, light, page = study(photo, h)

    def ink(d):
        x, y = d
        field = where[d] == "field"
        if light[d] < (0.4 if field else 0.46):
            return True
        if where[d] == "border" and kind[d] == "red":
            return True      # the motto
        if field and any(kind[n] in ("gold", "white") for n in around(x, y)):
            return False      # what's on the field stays clear of its lines
        return {
            "red": x % 3 == 1,
            "blue": y % 3 == 1,
            "green": (x + y) % 4 == 0,
            "gold": y % 4 == 0 and x % 4 == (0 if y % 8 == 0 else 2),
            "white": False,
        }[kind[d]]

    # A dot of paper around the outside, so the lines there show on a dark page.
    art = Image.new("P", (w, h))
    art.putpalette([0, 0, 0, 255, 255, 255, 255, 255, 255])
    art.putdata([(NONE if all(n in page for n in around(*d)) else WHITE) if d in page else INK if ink(d) else WHITE for d in dots])
    return art


if __name__ == "__main__":
    photo = Image.open(ROOT / "downloads/crest.jpg").convert("RGB").crop(CROP)
    photo = Image.merge("RGB", [c.point([min(255, round(v * 255 / p)) for v in range(256)]) for c, p in zip(photo.split(), PAPER)])
    for name, tall in {"crest": 480, "crest-medium": 360}.items():
        art = engrave(photo, tall)
        art.save(ROOT / f"public/{name}.png", bits=2, transparency=NONE, optimize=True)
        print(name, art.size)
    small(photo).save(ROOT / "public/crest-small.png", bits=4, transparency=bytes(range(0, 256, 17)), optimize=True)
