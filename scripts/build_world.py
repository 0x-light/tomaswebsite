#!/usr/bin/env python3
"""Builds the map data for /travels. Only needed again if borders change.

    python3 scripts/build_world.py ne_50m_admin_0_countries.geojson countries.json

Sources:
  Natural Earth 1:50m countries (public domain), nvkelso/natural-earth-vector
  Country facts (ODbL), mledoze/countries

It writes:
  data/world.json      which country is at each quarter degree, for the browser
  data/countries.json  names, capitals, continents, for build_site.py
Neither knows which countries were visited; that list is in build_site.py.
"""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 1440, 720
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

# Natural Earth draws these as part of France. Being in Paris isn't being there.
FRANCE_OVERSEAS = [
    # code, name, lon/lat box
    ("GF", "French Guiana", (-56, 1, -50, 7)),
    ("GP", "Guadeloupe", (-62, 15.6, -60.8, 17)),
    ("MQ", "Martinique", (-61.5, 14, -60.5, 15.2)),
    ("RE", "Réunion", (54, -22, 57, -20)),
    ("YT", "Mayotte", (44, -14, 46, -12)),
]
# Natural Earth gives Morocco the part of Western Sahara it controls. The border
# between them is a line of latitude, so everything south of it goes back.
SAHARA_NORTH = 27 + 40 / 60
# The UN geoscheme counts Cyprus in Asia.
CONTINENT_FIXES = {"CY": "Asia"}
OBSERVERS = {"VA", "PS"}
# Disputed, and not in the UN, but an African Union member and somewhere I've been.
ALSO = {"EH"}


def polygons(geometry):
    return [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]


def ring_area(ring):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))) / 2


def paint(grid, polys, index):
    """Even-odd scanline fill, sampling the centre of each cell."""
    for poly in polys:
        ys = [p[1] for p in poly[0]]
        first = max(0, math.floor((90 - max(ys)) / 180 * H))
        last = min(H - 1, math.ceil((90 - min(ys)) / 180 * H))
        for row in range(first, last + 1):
            lat = 90 - (row + 0.5) * 180 / H
            xs = []
            for ring in poly:
                for a, b in zip(ring, ring[1:]):
                    if (a[1] > lat) != (b[1] > lat):
                        xs.append(a[0] + (lat - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
            xs.sort()
            for x0, x1 in zip(xs[::2], xs[1::2]):
                lo = max(0, math.ceil((x0 + 180) / 360 * W - 0.5))
                hi = min(W - 1, math.floor((x1 + 180) / 360 * W - 0.5))
                for col in range(lo, hi + 1):
                    grid[row * W + col] = index


def reach(poly, lon, lat):
    """Degrees from the label point to the farthest corner of the main landmass."""
    k = math.cos(math.radians(lat))
    return max(math.hypot((x - lon) * k, y - lat) for x, y in poly[0])


def varint(n):
    out = ""
    while n >= 32:
        out += ALPHABET[(n & 31) | 32]
        n >>= 5
    return out + ALPHABET[n]


def main(shapes_path, facts_path):
    shapes = json.loads(Path(shapes_path).read_text())["features"]
    facts = json.loads(Path(facts_path).read_text())

    items = []  # code, name, polygons, label point
    for f in shapes:
        p = f["properties"]
        code = p["ISO_A2_EH"] if len(p["ISO_A2_EH"]) == 2 else ""
        polys = polygons(f["geometry"])
        if code == "FR":
            for o_code, o_name, (x0, y0, x1, y1) in FRANCE_OVERSEAS:
                mine = [q for q in polys if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in q[0])]
                polys = [q for q in polys if q not in mine]
                if mine:
                    items.append((o_code, o_name, mine, ((x0 + x1) / 2, (y0 + y1) / 2)))
        items.append((code, p["NAME_LONG"], polys, (p["LABEL_X"], p["LABEL_Y"])))

    names = {c["cca2"]: c["name"]["common"] for c in facts}
    # Big first, so enclaves and islands are painted last and never lost.
    items.sort(key=lambda it: -sum(ring_area(q[0]) for q in it[2]))

    grid = [0] * (W * H)
    countries = []
    for index, (code, name, polys, (lon, lat)) in enumerate(items, 1):
        paint(grid, polys, index)
        cell = min(H - 1, int((90 - lat) / 180 * H)) * W + min(W - 1, int((lon + 180) / 360 * W))
        if index not in grid:
            grid[cell] = index
        biggest = max(polys, key=lambda q: ring_area(q[0]))
        countries.append([code, names.get(code, name), round(lon, 2), round(lat, 2), round(reach(biggest, lon, lat), 1)])

    index = {c[0]: n for n, c in enumerate(countries, 1)}
    for row in range(int((90 - SAHARA_NORTH) / 180 * H + 0.5), H):
        for i in range(row * W, (row + 1) * W):
            if grid[i] == index["MA"]:
                grid[i] = index["EH"]

    runs, i = [], 0
    while i < len(grid):
        j = i
        while j < len(grid) and grid[j] == grid[i]:
            j += 1
        runs.append(varint(grid[i]) + varint(j - i))
        i = j

    world = {"w": W, "h": H, "countries": countries, "runs": "".join(runs)}
    out = ROOT / "data/world.json"
    out.write_text(json.dumps(world, ensure_ascii=False, separators=(",", ":")))
    print("wrote", out.relative_to(ROOT), out.stat().st_size, "bytes,", len(runs), "runs")

    table = {}
    for c in facts:
        code = c["cca2"]
        if not (c.get("unMember") or code in OBSERVERS | ALSO):
            continue
        continent = c["region"]
        if continent == "Americas":
            continent = "South America" if c["subregion"] == "South America" else "North America"
        table[code] = {
            "name": c["name"]["common"],
            "capital": c["capital"][0] if c["capital"] else "",
            "continent": CONTINENT_FIXES.get(code, continent),
        }
    out = ROOT / "data/countries.json"
    lines = ",\n".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in sorted(table.items()))
    out.write_text("{\n" + lines + "\n}\n")
    print("wrote", out.relative_to(ROOT), len(table), "countries")


if __name__ == "__main__":
    main(*sys.argv[1:3])
