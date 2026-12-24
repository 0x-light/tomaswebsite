"""Put the Library's covers side by side in a few sheets, so the shelf takes a few
requests and not one for each book.

build_site.py runs this when a cover or the order of the books has changed:

    python3 -I scripts/build_sheets.py key count,count,... slug slug ...

It reads public/covers/<slug>-small.png and -medium.png, and writes
public/covers/sheets/small-1.png and so on, with that many covers in each, and the
key. A dot takes one bit: black, or see-through as in the covers. Needs Pillow.
"""

import site
import sys
from pathlib import Path

sys.path.append(site.getusersitepackages())
from PIL import Image  # noqa: E402

COVERS = Path(__file__).resolve().parent.parent / "public/covers"
SHEETS = COVERS / "sheets"


def main():
    key, counts, *slugs = sys.argv[1:]
    counts = list(map(int, counts.split(",")))
    assert sum(counts) == len(slugs)
    SHEETS.mkdir(exist_ok=True)
    for old in SHEETS.glob("*.png"):
        old.unlink()
    for size in ("small", "medium"):
        left = iter(slugs)
        for n, count in enumerate(counts, 1):
            art = [Image.open(COVERS / f"{next(left)}-{size}.png").convert("RGBA") for _ in range(count)]
            sheet = Image.new("P", (sum(a.width for a in art), max(a.height for a in art)), 1)
            sheet.putpalette([0, 0, 0, 255, 255, 255])
            x = 0
            for a in art:
                sheet.paste(a.getchannel("A").point(lambda v: 0 if v > 127 else 1), (x, 0))
                x += a.width
            sheet.save(SHEETS / f"{size}-{n}.png", bits=1, transparency=1, optimize=True)
    (SHEETS / "key.txt").write_text(key + "\n")


if __name__ == "__main__":
    main()
