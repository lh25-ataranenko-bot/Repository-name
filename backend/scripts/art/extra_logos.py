"""Emblems for the brands the car-logos dataset lacks (see build_logos.py).

    python3 scripts/art/extra_logos.py <dir with downloaded PNGs> app/static/art

1. COMMONS: logos from Wikimedia Commons, only files Commons marks as public domain (nothing that needs
   an attribution line). Download each file's PNG rendering into the directory as <Brand>.png (the 500 px
   thumbnail on upload.wikimedia.org, at a polite pace).
2. SHEET: emblems cut from sources/brand-emblems.jpg, a picture of several badges supplied by the project
   owner. Each is cut off the sheet's dark background (a gradient fitted to the box's border, soft alpha,
   the background un-mixed from the edges so no grey fringe stays on a light page). They are drawn in
   chrome and colour and read on both themes, so they get no dark-theme variant.

Updates logos.json / logos-dark.json and logos-sources.json (brand → where the emblem came from).
"""

import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from build_logos import emblem, for_dark_theme, slug  # noqa: E402

COMMONS = {
    "Santana": "Santana Motor logo.svg",
    "Lynk & Co": "Lynk & Co 2016 logo.svg",
    "Neta": "Hozon Auto logo.png",
}
SHEET = Path(__file__).parent / "sources" / "brand-emblems.jpg"
BOXES = {  # left, top, right, bottom on the 1344×756 sheet; the caption under a badge is cut off by emblem()
    "Bogdan": (48, 26, 344, 239), "DR": (416, 31, 609, 244), "Gordon Murray": (741, 31, 929, 249),
    "Iran Khodro": (1036, 31, 1254, 249), "Lightyear": (48, 304, 354, 476), "Marussia": (401, 291, 624, 484),
    "Mobilize": (721, 291, 934, 489), "Moskvich": (1008, 291, 1282, 479), "Ravon": (216, 514, 486, 712),
    "Tenet": (561, 514, 784, 712), "Togg": (841, 526, 1132, 702),
}


def _background(rgb: np.ndarray) -> np.ndarray:
    """A linear gradient per channel fitted to the box's border, ignoring border pixels of a badge or shadow."""
    h, w, _ = rgb.shape
    ys, xs = np.mgrid[0:h, 0:w]
    m = np.zeros((h, w), bool)
    m[:4] = m[-4:] = True
    m[:, :4] = m[:, -4:] = True
    a = np.stack([xs[m], ys[m], np.ones(m.sum())], 1)
    out = np.zeros_like(rgb)
    for c in range(3):
        v, ok = rgb[..., c][m], np.ones(m.sum(), bool)
        for _ in range(4):
            coef, *_ = np.linalg.lstsq(a[ok], v[ok], rcond=None)
            r = np.abs(a @ coef - v)
            ok = r < max(4.0, 2.5 * float(np.median(r[ok])))
        out[..., c] = coef[0] * xs + coef[1] * ys + coef[2]
    return out


def _regions(mask: np.ndarray) -> list[np.ndarray]:
    h, w = mask.shape
    seen, out = np.zeros((h, w), bool), []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        q, pts = deque([(y, x)]), []
        seen[y, x] = True
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        out.append(np.array(pts))
    return out


def cut_out(im: Image.Image, lo: float = 10, hi: float = 34) -> Image.Image:
    """The badge alone on a transparent background. Background = pixels near the fitted gradient that touch
    the box's edge, or enclosed areas (the hole of a ring) that are mostly the gradient's colour."""
    rgb = np.asarray(im).astype(float)
    blur = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2))).astype(float)
    bg = _background(blur)
    d = np.sqrt(((blur - bg) ** 2).sum(2))
    h, w = d.shape
    is_bg = np.zeros((h, w), bool)
    for pts in _regions(d < hi):
        ys, xs = pts[:, 0], pts[:, 1]
        edge = ys.min() == 0 or xs.min() == 0 or ys.max() == h - 1 or xs.max() == w - 1
        if edge or (len(pts) > 25 and (d[ys, xs] < lo).mean() > 0.5):
            is_bg[ys, xs] = True
    t = np.clip((d - lo) / (hi - lo), 0, 1)
    alpha = np.where(is_bg, t * t * (3 - 2 * t), 1.0)
    a = np.maximum(alpha, 1e-3)[..., None]
    fg = np.where(alpha[..., None] > 0.98, rgb, np.clip((rgb - bg * (1 - a)) / a, 0, 255))
    return Image.fromarray(np.dstack([fg, alpha * 255]).astype(np.uint8), "RGBA")


def save(brand: str, im: Image.Image, dst: Path, logos: dict, dark: dict, dark_variant: bool) -> None:
    s = slug(brand)
    im = emblem(im)
    im.thumbnail((480, 480), Image.LANCZOS)
    im.save(dst / f"{s}.webp", quality=88, method=6)
    logos[brand] = f"{s}.webp"
    light = for_dark_theme(im) if dark_variant else None
    if light is not None:
        light.save(dst / f"{s}-dark.webp", quality=88, method=6)
        dark[brand] = f"{s}-dark.webp"
    else:
        dark.pop(brand, None)
        (dst / f"{s}-dark.webp").unlink(missing_ok=True)


def main(downloads: str, out: str) -> None:
    src, dst = Path(downloads), Path(out) / "logos"
    logos = json.loads((Path(out) / "logos.json").read_text())
    dark = json.loads((Path(out) / "logos-dark.json").read_text())
    sources = {}
    for brand, file in COMMONS.items():
        f = src / f"{brand}.png"
        if not f.exists():
            print("missing download:", brand)
            continue
        save(brand, Image.open(f).convert("RGBA"), dst, logos, dark, True)
        sources[brand] = {"source": "Wikimedia Commons", "file": file, "licence": "Public domain",
                          "url": "https://commons.wikimedia.org/wiki/File:" + file.replace(" ", "_")}
    sheet = Image.open(SHEET).convert("RGB")
    for brand, box in BOXES.items():
        save(brand, cut_out(sheet.crop(box)), dst, logos, dark, False)
        sources[brand] = {"source": "supplied by the project owner", "file": f"scripts/art/sources/{SHEET.name}"}
    for name, data in (("logos.json", logos), ("logos-dark.json", dark), ("logos-sources.json", sources)):
        (Path(out) / name).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(len(logos), "emblems,", len(dark), "dark variants")


if __name__ == "__main__":
    main(*sys.argv[1:3])
