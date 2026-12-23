"""Clean up Manet's flying raven for the Contact page.

    python3 -I scripts/raven.py

Reads a scan of the bookplate he drew for Le Corbeau, Mallarmé's translation of
The Raven, in 1875: downloads/raven/manet.png, from Wikimedia Commons, where it's
"Le Corbeau - Manet, Ex Libris (c.29).png" and in the public domain. Writes
public/raven.png, the bird in white on black and nothing around it. raven.js draws
it in cells of the size it needs. Then run build_site.py. Needs Pillow.
"""

import site
import sys
from pathlib import Path

sys.path.append(site.getusersitepackages())
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WIDTH = 1080

if __name__ == "__main__":
    scan = Image.open(ROOT / "downloads/raven/manet.png").convert("L")

    # The bird is all that's joined to its middle. The rest is dust on the paper.
    ink = scan.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: 255 * (v < 150))
    joined = ink.filter(ImageFilter.MaxFilter(5))
    ImageDraw.floodfill(joined, (1100, 480), 128)
    bird = ImageChops.multiply(ink, joined.point(lambda v: 255 * (v == 128)))

    # What's white inside it is where the brush ran dry: the eye, the beak, a few
    # feathers. That's a little wider here, or it's lost once the bird is small.
    solid = bird.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    page = solid.copy()
    ImageDraw.floodfill(page, (0, 0), 128)
    body = page.point(lambda v: 255 * (v != 128)).filter(ImageFilter.MinFilter(9))
    dry = scan.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: 255 * (v > 62)).filter(ImageFilter.MaxFilter(3))
    bird = ImageChops.subtract(bird, ImageChops.multiply(dry, body))

    bird = bird.crop(bird.getbbox())
    bird = bird.resize((WIDTH, round(bird.height * WIDTH / bird.width)), Image.LANCZOS)
    ImageOps.posterize(bird, 4).quantize(16).save(ROOT / "public/raven.png", bits=4, optimize=True)
    print("raven", bird.size, (ROOT / "public/raven.png").stat().st_size)
