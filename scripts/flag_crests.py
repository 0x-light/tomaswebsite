"""Hand-drawn emblems for build_flags.py.

These are too intricate to shrink automatically. Each function draws on a
Crest, a sparse set of dots over the flag's 96 × 72 grid: True is ink, False is
blank, and anything untouched keeps the flag's own pattern.
"""

import math


class Crest:
    def __init__(self):
        self.dots = {}
        self.tight = False  # no blank margin, for things that fill their area

    def set(self, x, y, on=True):
        self.dots[round(x), round(y)] = on

    def fill(self, test, box, on=True):
        x0, y0, x1, y1 = box
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if test(x, y):
                    self.set(x, y, on)

    def stamp(self, art, x0, y0, on=True):
        """Characters: # draws, . and space leave alone."""
        for y, row in enumerate(art.strip("\n").split("\n")):
            for x, ch in enumerate(row):
                if ch == "#":
                    self.set(x0 + x, y0 + y, on)

    def curve(self, point, steps=400):
        for i in range(steps + 1):
            self.set(*point(i / steps))

    def margin(self):
        """A blank edge all round, so the crest stands clear of the pattern."""
        for x, y in list(self.dots):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    self.dots.setdefault((x + dx, y + dy), False)


def shield(cx, top, half, height, straight):
    """Test for a shield: straight sides, then a rounded foot."""
    def inside(x, y):
        d = y - top
        if d < 0 or d >= height:
            return False
        if d <= straight:
            return abs(x - cx) <= half
        t = (d - straight) / (height - straight)
        return abs(x - cx) <= half * math.sqrt(1 - t * t)
    return inside


def outline(test):
    return lambda x, y: test(x, y) and not all(
        test(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
    )


def portugal(c):
    cx, cy, r = 38, 36, 18
    c.fill(lambda x, y: math.hypot(x - cx, y - cy) <= r, (18, 16, 58, 56), False)
    # The armillary sphere: rim, meridian, tropics, equator and ecliptic.
    c.fill(lambda x, y: r - 1.7 <= math.hypot(x - cx, y - cy) <= r + 0.3, (18, 16, 58, 56))
    turn = 2 * math.pi
    c.curve(lambda t: (cx + 13 * math.cos(t * turn), cy + r * math.sin(t * turn)))
    for dy, w in ((-10, 14), (0, 17), (10, 14)):
        c.curve(lambda t: (cx - w + 2 * w * t, cy + dy + 2 * math.sin(t * math.pi)))
    # The shield: a solid border with castles, and the five small shields.
    top = cy - 12
    c.fill(shield(cx, top - 1, 11, 26, 14), (20, 16, 56, 56), False)
    c.fill(shield(cx, top, 10, 24, 13), (20, 16, 56, 56))
    c.fill(shield(cx, top + 4, 6, 16, 9), (20, 16, 56, 56), False)
    for x, y in ((-8, 1), (0, 1), (8, 1), (-8, 10), (8, 10), (-5, 18), (5, 18)):
        c.stamp("##\n##", cx + x - (x > 0), top + y, False)
    for x, y in ((0, 0), (-4, 4), (0, 4), (4, 4), (0, 8)):
        c.stamp("###\n###\n.#.", cx + x - 1, top + 5 + y)


CROWN = """
..........#..........
.........###.........
..#...#...#...#...#..
.###.###.###.###.###.
..#################..
..#..#..#.#.#..#..#..
..#################..
"""
CASTLE = """
#.#.#.#
#######
.#####.
.#####.
.##.##.
.##.##.
###.###
"""
LION = """
..##..#
.####.#
..##..#
#####.#
..####.
.##.##.
##...##
"""
BARS = "\n".join(["#.#.#.#"] * 7)
CHAINS = """
#..#..#
.#.#.#.
..###..
###.###
..###..
.#.#.#.
#..#..#
"""


def spain(c):
    cx, top = 32, 29
    body = shield(cx, top, 10, 22, 17)
    c.fill(body, (10, 18, 54, 56), False)
    c.fill(outline(body), (10, 18, 54, 56))
    for i in range(20):
        c.set(cx, top + i)
    for i in range(-10, 11):
        c.set(cx + i, top + 10)
    c.stamp(CASTLE, cx - 8, top + 2)
    c.stamp(LION, cx + 2, top + 2)
    c.stamp(BARS, cx - 8, top + 12)
    c.stamp(CHAINS, cx + 2, top + 12)
    c.stamp(CROWN, cx - 10, top - 8)
    # The Pillars of Hercules, each with its ribbon.
    for side in (-1, 1):
        px = cx + side * 15
        c.fill(lambda x, y: abs(x - px) <= 1, (px - 3, top + 1, px + 3, top + 20))
        for y in (top - 1, top, top + 20, top + 21):
            c.fill(lambda x, y: abs(x - px) <= 2, (px - 3, y, px + 3, y))
        c.stamp("#\n#", px, top - 3)
        for y0 in (top + 6, top + 12):
            for x in range(-3, 4):
                c.set(px + x, y0 + x * side // 2, True)
                c.set(px + x, y0 + 1 + x * side // 2, False)
                c.set(px + x, y0 + 2 + x * side // 2, True)


TIARA = """
.......#.......
......###......
.......#.......
......###......
.....#...#.....
....#..#..#....
....#######....
...#.......#...
...#.#.#.#.#...
...#########...
..#.........#..
..#..#.#.#..#..
..###########..
..#.........#..
..#.#.#.#.#.#..
..###########..
...#########...
"""


def vatican(c):
    cx = 72
    # Two keys crossed: gold drawn solid, silver drawn as an outline.
    for side, solid in ((-1, False), (1, True)):
        x0, y0, ux, uy = cx - side * 12, 54, side * 0.6, -0.8

        def key(x, y):
            dx, dy = x - x0, y - y0
            along, across = dx * ux + dy * uy, dx * side * 0.8 + dy * 0.6
            shaft = -1 <= along <= 40 and abs(across) <= 1.5
            bit = 30 <= along <= 40 and 0 <= across <= 8 and not (34 <= along <= 35.6 and across > 3)
            bow = 2.4 <= math.hypot(along + 5, across) <= 5.6
            return shaft or bit or bow

        box = (cx - 24, 14, cx + 23, 70)
        c.fill(lambda x, y: any(key(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)), box, False)
        c.fill(key if solid else outline(key), box)
    c.fill(lambda x, y: abs(x - cx) <= 6 and y < 24, (cx - 7, 11, cx + 7, 24), False)
    c.stamp(TIARA, cx - 7, 6)


FIJI_LION = """
.###........##.
#####......#...
.####.....##...
..###########..
.############..
#..#########...
..##.#..##.#...
.##..##.##.##..
"""
CANE = """
#...#...#
.#..#..#.
..#.#.#..
#..###..#
.#..#..#.
..#.#.#..
...###...
....#....
....#....
"""
PALM = """
..##.##..
.#..#..#.
#.#####.#
#.#.#.#.#
....#....
....#....
...##....
...#.....
.######..
"""
DOVE = """
......##.
#....####
##..###..
.######..
..#####..
...###...
....#....
"""
BANANAS = """
...##....
..####...
.#.##.#..
##.##.##.
##.##.##.
#..##..#.
...##....
"""


def fiji(c):
    cx, top = 72, 22
    body = shield(cx, top, 14, 38, 20)
    box = (54, 18, 90, 62)
    c.fill(body, box, False)
    c.fill(outline(body), box)
    # Red chief with the lion, then St George's cross and the four quarters.
    c.fill(lambda x, y: body(x, y) and y < top + 11, box)
    c.stamp(FIJI_LION, cx - 7, top + 2, False)
    c.fill(lambda x, y: body(x, y) and y > top + 10 and (abs(x - cx) <= 1 or 23 <= y - top <= 25), box)
    c.stamp(CANE, cx - 12, top + 13)
    c.stamp(PALM, cx + 4, top + 13)
    c.stamp(DOVE, cx - 11, top + 27)
    c.stamp(BANANAS, cx + 3, top + 27)
    c.margin()
    c.tight = True
    union_jack(c, 48, 36)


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


def box_of(cx, cy, r):
    r = math.ceil(r) + 1
    return int(cx) - r, int(cy) - r, int(cx) + r, int(cy) + r


def union_jack(c, w, h):
    """The whole flag, or a corner of one. Small ones get solid red."""
    cx, cy, k = (w - 1) / 2, (h - 1) / 2, h / w
    small = w < 60
    red, white, arm, thin = h * 0.1, h * 0.165, h * 0.095, h * 0.062
    for y in range(h):
        for x in range(w):
            dx, dy = x - cx, y - cy
            near = min(abs(dx), abs(dy))
            # Distance from this quarter's diagonal, positive on the red side.
            d = (abs(dy) - k * abs(dx)) / math.hypot(1, k) * (-1 if dx * dy > 0 else 1)
            if near <= red:
                edge = near > red - 1 and not small
                on = small or edge or x % 3 == 1
            elif near <= white:
                on = False
            elif abs(d) <= arm:
                on = 0 <= d <= thin
            else:
                on = y % 3 == 1
            c.set(x, y, on)
    if small:
        for x in range(w + 1):
            c.set(x, h, True)
        for y in range(h + 1):
            c.set(w, y, True)


def britain(c):
    c.tight = True
    union_jack(c, 96, 72)


def australia(c):
    c.fill(star(24, 54, 10, 7, 0.45), box_of(24, 54, 10))
    c.margin()
    c.tight = True
    union_jack(c, 48, 36)


def new_zealand(c):
    c.tight = True
    union_jack(c, 48, 36)


BIRD = """
..##....
.####...
##.##...
...###..
...####.
...#####
...#####
....####
....###.
....##..
..#####.
..#####.
"""


def zimbabwe(c):
    shape = star(17, 38, 17, 5, 0.5)
    c.fill(shape, box_of(17, 38, 17), False)
    c.fill(outline(shape), box_of(17, 38, 17))
    c.stamp(BIRD, 13, 31)


EAGLE = """
##.....................##
####.......###.......####
.######...####.....######
..########..##..########.
....#################....
......#############......
.........#######.........
..........#####..........
.........##.#.##.........
"""


def zambia(c):
    c.stamp(EAGLE, 66, 10)


def mozambique(c):
    c.fill(star(15, 37, 14, 5, 0.5), box_of(15, 37, 14))
    # An open book, with the hoe and rifle crossed above it.
    for i in range(9):
        c.set(11 + i, 39 - i, False)
        c.set(19 - i, 39 - i, False)
    c.stamp("###.###\n###.###\n###.###", 12, 41, False)


def india(c):
    cx, cy = 48, 36
    c.fill(lambda x, y: math.hypot(x - cx, y - cy) <= 2, box_of(cx, cy, 2))
    c.fill(lambda x, y: 8.6 <= math.hypot(x - cx, y - cy) <= 10.4, box_of(cx, cy, 11))
    for i in range(12):
        a = math.pi * i / 6
        c.curve(lambda t: (cx + 9 * t * math.cos(a), cy + 9 * t * math.sin(a)), 40)


def sun(c, cx, cy, disc, reach):
    c.fill(lambda x, y: math.hypot(x - cx, y - cy) <= disc, box_of(cx, cy, disc))
    c.fill(lambda x, y: disc < math.hypot(x - cx, y - cy) <= reach
           and math.cos(16 * math.atan2(y - cy, x - cx)) > 0.35 + 0.6 * (math.hypot(x - cx, y - cy) - disc) / (reach - disc)
           and math.hypot(x - cx, y - cy) > disc + 1.2, box_of(cx, cy, reach))


def argentina(c):
    sun(c, 48, 36, 4.5, 10.6)


def uruguay(c):
    sun(c, 19, 19, 7, 15.6)
    # The Sun of May has a face.
    for x, y in ((16, 17), (17, 17), (21, 17), (22, 17), (19, 19), (19, 20), (17, 22), (18, 23), (19, 23), (20, 23), (21, 22)):
        c.set(x, y, False)


def mauritania(c):
    c.fill(lambda x, y: math.hypot(x - 48, y - 30) <= 22 and math.hypot(x - 48, y - 22) > 22.6, (20, 8, 76, 58))
    c.fill(star(48, 27, 9), box_of(48, 27, 9))


CONDOR = """
##...........##
.####..#..####.
..###########..
....#######....
......###......
"""


def bolivia(c):
    cx, cy = 48, 38
    ring = lambda x, y: math.hypot((x - cx) / 7, (y - cy) / 7.6)  # noqa: E731
    # Flags fanned out on each side, then the oval over them.
    for side in (-1, 1):
        for o in range(3):
            for t in (0, 1):
                c.curve(lambda u: (cx + side * (6 + 8 * u), cy - 6 + o * 5 + t - 3 * u + (1 - u) * 2), 40)
    c.fill(lambda x, y: ring(x, y) <= 1.15, box_of(cx, cy, 10), False)
    c.fill(lambda x, y: 0.86 <= ring(x, y) <= 1.08, box_of(cx, cy, 10))
    c.fill(lambda x, y: y - cy >= -1 + abs(x - cx + 1) * 0.9 and ring(x, y) < 0.9, box_of(cx, cy, 9))
    c.stamp("##\n##", cx + 2, cy - 5)
    c.stamp(CONDOR, cx - 7, cy - 13)


def paraguay(c):
    cx, cy = 48, 36
    d = lambda x, y: math.hypot(x - cx, y - cy)  # noqa: E731
    c.fill(lambda x, y: 9.2 <= d(x, y) <= 10.5, box_of(cx, cy, 11))
    c.fill(star(cx, cy, 4.6), box_of(cx, cy, 5))
    # A wreath, open at the top.
    c.fill(lambda x, y: 5.6 <= d(x, y) <= 7.6 and math.sin(14 * math.atan2(y - cy, x - cx)) > -0.1
           and not (abs(x - cx) < 3 and y < cy), box_of(cx, cy, 8))


def venezuela(c):
    for i in range(8):
        a = math.pi * (0.95 - i * 0.9 / 7)
        c.stamp("..#..\n#####\n.###.\n.#.#.", round(48 + 21 * math.cos(a)) - 2, round(47 - 18 * math.sin(a)) - 2)


def united_states(c):
    c.tight = True
    for y in range(39):
        for x in range(56):
            c.set(x, y, y % 4 == 0 or x == 55 or y == 38)
    for row in range(9):
        odd = row % 2
        for i in range(6 - odd):
            c.stamp(".#.\n###\n.#.", 4 + 4 * odd + i * 9, 1 + row * 4)


def western_sahara(c):
    # A crescent opening towards the star.
    c.fill(lambda x, y: math.hypot(x - 52, y - 35.5) <= 9.5 and math.hypot(x - 56, y - 35.5) > 8.2, (40, 24, 64, 47))
    c.fill(star(59, 36, 5.5), box_of(59, 36, 6))


def senegal(c):
    c.fill(star(47.5, 36, 10), box_of(48, 36, 10))


def plain(code, x, y, k):
    """The colour letter under an emblem, or k where there isn't one."""
    middle = 24 <= y < 48
    if code == "EH":
        if x / 34 + abs(y - 35.5) / 36 < 1:
            return "r"
        return "k" if y < 24 else "w" if y < 48 else "g"
    if code == "SN":
        return "gyr"[x // 32]
    if code == "PT":
        return "g" if x < 38 else "r"
    if code == "ES":
        return "y" if 18 <= y < 54 else "r"
    if code == "VA":
        return "y" if x < 48 else "w"
    if code == "FJ" and x > 50:
        return "s"
    if code in ("AR", "IN", "PY") and middle:
        return "w"
    if code == "BO" and middle:
        return "y"
    if code == "VE" and middle:
        return "b"
    if code == "AU" and x < 48 and y > 36:
        return "b"
    if code == "UY" and x < 38 and y < 38:
        return "w"
    if code == "MR" and 12 <= y < 60:
        return "g"
    if code == "ZM" and x > 58 and y < 23:
        return "g"
    if code == "MZ" and x / 42 + abs(y - 36) / 36 < 0.93:
        return "r"
    if code == "ZW" and x < 40 and k in "ry" and x / 44 + abs(y - 36) / 36 < 0.95:
        return "w"
    return k


CRESTS = {
    "PT": portugal, "ES": spain, "VA": vatican, "FJ": fiji, "GB": britain, "AU": australia, "NZ": new_zealand,
    "ZW": zimbabwe, "ZM": zambia, "MZ": mozambique, "IN": india, "AR": argentina, "UY": uruguay, "MR": mauritania,
    "BO": bolivia, "PY": paraguay, "VE": venezuela, "US": united_states, "EH": western_sahara, "SN": senegal,
}

# Simple enough to draw from nothing, so there is no SVG to convert.
FROM_SCRATCH = ["EH", "SN"]


def crest(code):
    c = Crest()
    CRESTS[code](c)
    if not c.tight:
        c.margin()
    return c.dots
