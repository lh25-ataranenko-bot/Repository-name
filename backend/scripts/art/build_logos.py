"""Brand emblems for the car pictures, from a checkout of filippofilip95/car-logos-dataset.

    python3 scripts/art/build_logos.py <car-logos-dataset> app/seed/models.json app/static/art

Keeps the emblem alone: a logo whose wordmark sits under the badge (Mercedes-Benz, Mazda, Škoda…)
is cut to its tallest block. Writes logos/<slug>.webp and logos.json {brand: file}. A logo drawn mostly in black or dark grey also gets
logos/<slug>-dark.webp for the dark theme, its dark neutral parts turned light (coloured parts kept),
listed in logos-dark.json.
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

# logos whose wordmark sits inside the badge (Nissan: arc, NISSAN, arc): keep them whole
WHOLE = {"nissan"}
ALIAS = {"baic": "baic-motor", "gac": "gac-group", "force": "force-motors", "hindustan": "hindustan-motors", "gta": "spania-gta"}


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def emblem(im: Image.Image, whole: bool = False) -> Image.Image:
    a = np.asarray(im)[..., 3] > 20
    if whole:
        ys, xs = np.where(a)
        return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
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


def for_dark_theme(im: Image.Image) -> Image.Image | None:
    """The logo with its dark neutral pixels made light, or None when there are few of them."""
    a = np.asarray(im).astype(float)
    rgb, alpha = a[..., :3], a[..., 3]
    lum = rgb @ [0.299, 0.587, 0.114]
    sat = rgb.max(2) - rgb.min(2)
    dark = (alpha > 40) & (lum < 110) & (sat < 30)
    if dark.sum() < 0.25 * (alpha > 40).sum():
        return None
    out = a.copy()
    out[..., :3][dark] = (255 - lum[dark] * 0.55)[:, None]
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def main(dataset: str, models: str, out: str) -> None:
    src = Path(dataset) / "logos" / "optimized"
    dst = Path(out) / "logos"
    dst.mkdir(parents=True, exist_ok=True)
    found, dark = {}, {}
    for b in json.loads(Path(models).read_text())["brands"]:
        s = slug(b["name"])
        f = src / f"{ALIAS.get(s, s)}.png"
        if not f.exists():
            continue
        im = emblem(Image.open(f).convert("RGBA"), s in WHOLE)
        im.thumbnail((480, 480), Image.LANCZOS)
        im.save(dst / f"{s}.webp", quality=88, method=6)
        found[b["name"]] = f"{s}.webp"
        light = for_dark_theme(im)
        if light is not None:
            light.save(dst / f"{s}-dark.webp", quality=88, method=6)
            dark[b["name"]] = f"{s}-dark.webp"
    (Path(out) / "logos.json").write_text(json.dumps(found, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    (Path(out) / "logos-dark.json").write_text(json.dumps(dark, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(len(found), "emblems,", len(dark), "with a dark-theme version")


if __name__ == "__main__":
    main(*sys.argv[1:4])
