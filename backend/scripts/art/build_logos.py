"""Brand emblems for the car pictures, from a checkout of filippofilip95/car-logos-dataset.

    python3 scripts/art/build_logos.py <car-logos-dataset> app/seed/models.json app/static/art

Keeps the emblem alone: a logo whose wordmark sits under the badge (Mercedes-Benz, Mazda, Škoda…)
is cut to its tallest block. Writes logos/<slug>.webp and logos.json {brand: file}.
Brands the dataset lacks get no emblem; the picture then shows the brand's name instead.
The logos are trademarks of their owners and are shown only to identify the make.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image

ALIAS = {"baic": "baic-motor", "gac": "gac-group", "force": "force-motors", "hindustan": "hindustan-motors", "gta": "spania-gta"}


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def emblem(im: Image.Image) -> Image.Image:
    a = np.asarray(im)[..., 3] > 20
    rows = a.any(1)
    gap = max(2, int(len(rows) * 0.02))
    segs, start, last, empty = [], None, 0, 0
    for y, r in enumerate(rows):
        if r:
            start = y if start is None else start
            last, empty = y, 0
        elif start is not None:
            empty += 1
            if empty >= gap:
                segs.append((start, last))
                start = None
    if start is not None:
        segs.append((start, last))
    t, b = max(segs, key=lambda z: z[1] - z[0])
    xs = np.where(a[t:b + 1].any(0))[0]
    return im.crop((int(xs[0]), t, int(xs[-1]) + 1, b + 1))


def main(dataset: str, models: str, out: str) -> None:
    src = Path(dataset) / "logos" / "optimized"
    dst = Path(out) / "logos"
    dst.mkdir(parents=True, exist_ok=True)
    found = {}
    for b in json.loads(Path(models).read_text())["brands"]:
        s = slug(b["name"])
        f = src / f"{ALIAS.get(s, s)}.png"
        if not f.exists():
            continue
        im = emblem(Image.open(f).convert("RGBA"))
        im.thumbnail((480, 480), Image.LANCZOS)
        im.save(dst / f"{s}.webp", quality=88, method=6)
        found[b["name"]] = f"{s}.webp"
    (Path(out) / "logos.json").write_text(json.dumps(found, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(len(found), "emblems")


if __name__ == "__main__":
    main(*sys.argv[1:4])
