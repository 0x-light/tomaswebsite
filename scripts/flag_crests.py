"""Emblems for build_flags.py.

ART lists the flags whose emblem is too intricate for flat patterns: where it
is, and the colours it lies on. build_flags.py engraves the artwork there.
Positions are in 96ths of the flag's width.
"""

import math

ART = {
    # code: ((left, top, right, bottom), colours behind it)
    "PT": ((16, 14, 60, 58), "gr"),
    "ES": ((8, 18, 56, 54), "y"),
    "FJ": ((52, 14, 94, 66), "s"),
    "ZW": ((1, 14, 36, 58), "w"),
    "ZM": ((54, 2, 96, 23), "g"),
    "MZ": ((1, 14, 36, 58), "r"),
    "IN": ((34, 24, 62, 48), "w"),
    "AR": ((34, 24, 62, 48), "w"),
    "UY": ((0, 0, 40, 39), "w"),
    "BO": ((30, 24, 66, 48), "y"),
    "PY": ((34, 24, 62, 48), "w"),
}


def star(cx, cy, r, points=5, inner=0.4):
    """Test for a star standing on two points."""
    corners = []
    for i in range(points * 2):
        a, d = math.pi * i / points - math.pi / 2, r if i % 2 == 0 else r * inner
        corners.append((cx + d * math.cos(a), cy + d * math.sin(a)))

    def inside(x, y):
        hit = False
        for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
            if (ay > y) != (by > y) and x < ax + (y - ay) / (by - ay) * (bx - ax):
                hit = not hit
        return hit
    return inside


def western_sahara(x, y):
    # A crescent opening towards the star.
    if math.hypot(x - 52, y - 36) <= 9.5 and math.hypot(x - 56, y - 36) > 8.2 or star(59, 36, 5.5)(x, y):
        return "r"
    if x / 34 + abs(y - 36) / 36 < 1:
        return "r"
    return "k" if y < 24 else "w" if y < 48 else "g"


def senegal(x, y):
    return "g" if star(48, 36, 10)(x, y) else "gyr"[min(2, int(x // 32))]


# Simple enough to draw from nothing, so there is no SVG to convert.
FROM_SCRATCH = {"EH": western_sahara, "SN": senegal}


def vatican():
    """The keys and tiara, simplified: the ropes and ribbons on the real one
    turn to mush at this size. Returns dots on the 192 x 144 grid."""
    dots, cx = {}, 144
    around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]

    def draw(test, box, solid=False):
        x0, y0, x1, y1 = box
        cells = {(x, y) for y in range(y0, y1) for x in range(x0, x1) if test(x, y)}
        for x, y in cells:
            for a in range(-2, 3):
                for b in range(-2, 3):
                    if (x + a, y + b) not in cells:
                        dots[x + a, y + b] = False
        for x, y in cells:
            dots[x, y] = solid or not all((x + a, y + b) in cells for a, b in around)

    # Silver is an outline, gold is solid.
    for side, solid in ((-1, False), (1, True)):
        x0, y0, ux, uy = cx - side * 25, 109, side * 0.6, -0.8

        def key(x, y):
            dx, dy = x - x0, y - y0
            along, across = dx * ux + dy * uy, dx * side * 0.8 + dy * 0.6
            shaft = -2 <= along <= 82 and abs(across) <= 2.6
            collar = (2 <= along <= 5 or 56 <= along <= 59) and abs(across) <= 4.6
            teeth = 62 <= along <= 80 and 0 <= across <= 17
            # A cross cut through the teeth, open at the edge.
            cut = (69.5 <= along <= 72.5 and across > 6) or (65.5 <= along <= 76.5 and 9 <= across <= 11.5)
            r, a = math.hypot(along + 12, across), math.atan2(across, along + 12)
            bow = r <= 12 + 0.8 * math.cos(8 * a) and not r <= 4.6 + 2.6 * math.cos(4 * a)
            return shaft or collar or (teeth and not cut) or bow

        draw(key, (cx - 48, 28, cx + 49, 142), solid)

    # The tiara: a dome with three crowns, and a cross on top.
    def half(y):
        t = (y - 14) / 34
        return 14.5 * math.sin(math.pi * (0.13 + 0.45 * t))

    def tiara(x, y):
        d = abs(x - cx)
        return 14 <= y <= 48 and d <= half(y)

    draw(tiara, (cx - 18, 12, cx + 19, 50))
    for top in (21, 31, 41):
        for x in range(cx - 18, cx + 19):
            for y in range(top - 3, top + 5):
                if not tiara(x, y):
                    continue
                d = abs(x - cx)
                band = y in (top, top + 4) or top < y < top + 4 and d % 4 == 2 and y == top + 2
                point = y < top and d % 6 <= (y - top + 3) // 2
                if band or point:
                    dots[x, y] = True
    for x, y in [(cx, y) for y in range(6, 14)] + [(cx + a, 8) for a in range(-2, 3)]:
        dots[x, y] = True
    return dots


DRAWN = {"VA": vatican}
