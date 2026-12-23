"""Draws the small continents for the table on /travels, from the map data.

    python3 scripts/build_continents.py

Reads data/world.json and data/countries.json (from build_world.py) and writes
data/continents.json: rows of dots, two to the pixel, for build_site.py. Countries
go where the table counts them, except that Russia is split at the Urals.
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 36, 28
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

# The point each is seen from, and how much of it to show: west, south, east, north.
VIEWS = {
    "Africa": ((18, 3), (-20, -36, 52, 38)),
    "Asia": ((88, 32), (26, -11, 190, 78)),
    "Europe": ((18, 54), (-25, 34, 60, 72)),
    "North America": ((-92, 46), (-168, 7, -15, 84)),
    "South America": ((-60, -20), (-82, -56, -34, 13)),
    "Oceania": ((146, -26), (112, -48, 180, 0)),
}


def world():
    raw = json.loads((ROOT / "data/world.json").read_text())
    grid, digits = [], iter(raw["runs"])

    def number():
        n = shift = 0
        for ch in digits:
            v = ALPHABET.index(ch)
            n |= (v & 31) << shift
            shift += 5
            if not v & 32:
                return n
        return None

    while (i := number()) is not None:
        grid += [i] * number()
    return raw["w"], raw["h"], grid, [None] + [c[0] for c in raw["countries"]]


def draw(name, w, h, grid, codes, countries):
    (lon0, lat0), (west, south, east, north) = VIEWS[name]
    a, sin0, cos0 = math.radians(lon0), math.sin(math.radians(lat0)), math.cos(math.radians(lat0))

    def belongs(lon, lat):
        turned = lon + 360 if lon < west else lon
        if not (west <= turned <= east and south <= lat <= north):
            return False
        code = codes[grid[min(h - 1, int((90 - lat) / 180 * h)) * w + int((lon + 180) / 360 * w) % w]]
        if code == "RU":
            return name == ("Europe" if 0 < lon < 60 else "Asia")
        if code in ("GL", "GF"):
            return name == ("North America" if code == "GL" else "South America")
        return code in countries and countries[code]["continent"] == name

    # Equal-area, as seen from straight above.
    points = []
    for j in range(h):
        for i in range(w):
            lon, lat = (i + 0.5) / w * 360 - 180, 90 - (j + 0.5) / h * 180
            if belongs(lon, lat):
                p, l = math.radians(lat), math.radians(lon) - a
                k = math.sqrt(2 / (1 + sin0 * math.sin(p) + cos0 * math.cos(p) * math.cos(l)))
                points.append((k * math.cos(p) * math.sin(l), k * (cos0 * math.sin(p) - sin0 * math.cos(p) * math.cos(l))))
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    scale = min(W / (max(xs) - min(xs)), H / (max(ys) - min(ys)))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def land(px, py):
        x, y = (px - W / 2) / scale + mx, (H / 2 - py) / scale + my
        r = math.hypot(x, y)
        if not 0 < r < 2:
            return False
        c = 2 * math.asin(r / 2)
        lat = math.degrees(math.asin(math.cos(c) * sin0 + y * math.sin(c) * cos0 / r))
        lon = lon0 + math.degrees(math.atan2(x * math.sin(c), r * cos0 * math.cos(c) - y * sin0 * math.sin(c)))
        return belongs((lon + 180) % 360 - 180, lat)

    # A dot is on if at least half of it is land.
    parts = [(i + 0.5) / 5 for i in range(5)]
    dots = {(x, y) for x in range(W) for y in range(H) if sum(land(x + a, y + b) for a in parts for b in parts) > 12}
    # Specks go: they'd look like dust.
    left, kept = set(dots), set()
    while left:
        todo = [left.pop()]
        island = set(todo)
        while todo:
            x, y = todo.pop()
            near = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & left
            left -= near
            island |= near
            todo += near
        if len(island) > 2:
            kept |= island
    return ["".join("#" if (x, y) in kept else "." for x in range(W)) for y in range(H)]


if __name__ == "__main__":
    countries = json.loads((ROOT / "data/countries.json").read_text())
    planet = world()
    out = ROOT / "data/continents.json"
    out.write_text(json.dumps({name: draw(name, *planet, countries) for name in VIEWS}, indent=1) + "\n")
    print("wrote", out.relative_to(ROOT))
