#!/usr/bin/env python3
"""Lists the covers that exist for each book in BOOKS, from Open Library.

    python3 scripts/find_covers.py

Writes data/cover-options.json, which the cover picker reads. To pick, run the
dev server and open /__covers__. Only ids are stored here, not pictures.
"""

import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from build_site import BOOKS, ROOT, fold, slug

MOST = 60
# Open Library files these under their original titles, or other English ones.
ALSO = {
    "Swann's Way": ["Du côté de chez Swann", "The Way by Swann's"],
    "Chess Story": ["Schachnovelle", "The Royal Game", "Chess"],
    "Under the Glacier": ["Kristnihald undir Jökli", "Christianity at Glacier"],
    "Vol de Nuit": ["Night Flight"],
    "Death in Midsummer": ["Manatsu no shi"],
    "The Trial": ["Der Prozess", "Der Process"],
    "Blindness": ["Ensaio sobre a cegueira"],
}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "cover-picker/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=40) as r:
                return json.load(r)
        except OSError:
            if attempt == 2:
                raise


def plain(title):
    return re.sub(r"[^a-z0-9]+", " ", fold(title)).strip()


def covers(book):
    title, _, author, _ = book
    names = [title, *ALSO.get(title, [])]
    works = {}
    for name in names:
        query = urllib.parse.urlencode({"title": name, "author": author.split()[-1], "fields": "key,title", "limit": 20})
        for doc in get("https://openlibrary.org/search.json?" + query)["docs"]:
            # The book itself, perhaps with a subtitle, but not collections.
            found = plain(doc["title"])
            if any(found == plain(n) or found.startswith(plain(n) + " ") for n in names) and not re.search(r"[/;&]", doc["title"]):
                works[doc["key"]] = doc["title"]
    options = {}
    for key in works:
        for ed in get(f"https://openlibrary.org{key}/editions.json?limit=1000")["entries"]:
            year = re.search(r"\b(1[89]|20)\d\d\b", ed.get("publish_date", ""))
            for c in ed.get("covers") or []:
                if c and c > 0:
                    lang = ((ed.get("languages") or [{}])[0].get("key") or "").split("/")[-1]
                    options.setdefault(c, {"id": c, "by": (ed.get("publishers") or [""])[0], "year": year.group() if year else "", "lang": lang})
    # English first, then with known publishers, spread by newest scan.
    ranked = sorted(options.values(), key=lambda o: (o["lang"] not in ("eng", ""), not o["by"], -o["id"]))
    return slug(title), {"title": title, "author": author, "options": ranked[:MOST]}


def main():
    with ThreadPoolExecutor(4) as pool:
        found = dict(pool.map(covers, BOOKS))
    (ROOT / "data/cover-options.json").write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":")))
    for s, b in found.items():
        print(f"{len(b['options']):3} {s}")


if __name__ == "__main__":
    main()
