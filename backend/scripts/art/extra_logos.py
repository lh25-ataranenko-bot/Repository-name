"""Emblems for the brands the car-logos dataset lacks (see build_logos.py).

    python3 scripts/art/extra_logos.py <dir with downloaded PNGs> app/static/art

1. Logos from Wikimedia Commons, only files Commons marks as public domain (nothing that needs an
   attribution line), listed in COMMONS with their file page. Download each file's PNG rendering into the directory as <Brand>.png
   (the 500 px thumbnail on upload.wikimedia.org, at a polite pace).
2. Brands with no freely licensed logo get a plain monogram badge (initials on a neutral disc). It is not
   the maker's logo, only a marker so the tile and the car picture are not empty; replace it when a free
   logo appears.

Updates logos.json / logos-dark.json and writes logos-sources.json (brand → where the emblem came from),
kept as a record; the site only uses it to label the monograms.
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from build_logos import emblem, for_dark_theme, slug  # noqa: E402

COMMONS = {
    "Santana": ("Santana Motor logo.svg", "Public domain"),
    "Tenet": ("Tenet Logo.png", "Public domain"),
    "Togg": ("TOGG logo.svg", "Public domain"),
    "Lynk & Co": ("Lynk & Co 2016 logo.svg", "Public domain"),
    "Neta": ("Hozon Auto logo.png", "Public domain"),
    "Moskvich": ("Logo of Moskvich.svg", "Public domain"),
}
# Also the fallback for a COMMONS brand whose file could not be downloaded yet (rerun later to replace it).
MONOGRAMS = {"Iran Khodro": "IK", "Mobilize": "M", "Tenet": "T", "Togg": "TG", "Moskvich": "MK", "Bogdan": "B", "DR": "DR", "Gordon Murray": "GMA", "Lightyear": "LY", "Marussia": "M", "Ravon": "R"}
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"


def monogram(text: str, ring: tuple[int, int, int], ink: tuple[int, int, int]) -> Image.Image:
    """Initials in a thin ring: a neutral badge, drawn large and scaled down for smooth edges."""
    n = 960
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((24, 24, n - 24, n - 24), outline=ring + (255,), width=44)
    size = {1: 520, 2: 400, 3: 300}[len(text)]
    font = ImageFont.truetype(FONT, size)
    box = d.textbbox((0, 0), text, font=font)
    d.text(((n - (box[2] - box[0])) / 2 - box[0], (n - (box[3] - box[1])) / 2 - box[1]), text, font=font, fill=ink + (255,))
    return im.resize((480, 480), Image.LANCZOS)


def main(downloads: str, out: str) -> None:
    src, dst = Path(downloads), Path(out) / "logos"
    logos = json.loads((Path(out) / "logos.json").read_text())
    dark = json.loads((Path(out) / "logos-dark.json").read_text())
    sources_file = Path(out) / "logos-sources.json"
    sources = json.loads(sources_file.read_text()) if sources_file.exists() else {}
    for brand, (file, licence) in COMMONS.items():
        f = src / f"{brand}.png"
        if not f.exists():
            print("missing download:", brand)
            continue
        s = slug(brand)
        im = emblem(Image.open(f).convert("RGBA"))
        im.thumbnail((480, 480), Image.LANCZOS)
        im.save(dst / f"{s}.webp", quality=88, method=6)
        logos[brand] = f"{s}.webp"
        light = for_dark_theme(im)
        if light is not None:
            light.save(dst / f"{s}-dark.webp", quality=88, method=6)
            dark[brand] = f"{s}-dark.webp"
        sources[brand] = {"source": "Wikimedia Commons", "file": file, "licence": licence,
                          "url": "https://commons.wikimedia.org/wiki/File:" + file.replace(" ", "_")}
    for brand, text in MONOGRAMS.items():
        if brand in logos and sources.get(brand, {}).get("source") != "monogram":
            continue  # a real emblem is already there
        s = slug(brand)
        monogram(text, (92, 102, 116), (60, 68, 80)).save(dst / f"{s}.webp", quality=90, method=6)
        monogram(text, (176, 186, 198), (214, 221, 230)).save(dst / f"{s}-dark.webp", quality=90, method=6)
        logos[brand], dark[brand] = f"{s}.webp", f"{s}-dark.webp"
        sources[brand] = {"source": "monogram", "note": "Не логотип виробника: значок з ініціалами, доки немає вільної емблеми"}
    for name, data in (("logos.json", logos), ("logos-dark.json", dark), ("logos-sources.json", sources)):
        (Path(out) / name).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(len(logos), "emblems,", len(dark), "dark variants")


if __name__ == "__main__":
    main(*sys.argv[1:3])
