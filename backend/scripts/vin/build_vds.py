"""Build app/seed/vin_vds.json: what the descriptor part of a VIN (positions 4–9) says, maker by maker.

Sources:
  * Wikibooks, "Vehicle Identification Numbers (VIN codes)" (CC BY-SA 4.0) — the per-maker pages are
    downloaded with `fetch` below; the code tables are parsed by wikiparse.py;
  * hand-written tables in manual.py for makers or markets those pages do not cover (European Nissan,
    Mitsubishi, Renault/Dacia, Peugeot/Citroën, Opel, Ford Europe).

Every code maps to items: which catalogue models (with model years) it means, and the engine (displacement,
power, fuel), body and drive the description names.  The decoder (app/services/vin.py) picks the items whose
models and years fit the VIN.

    python3 build_vds.py fetch <dir>                # download the wikitext once
    python3 build_vds.py build <dir> ../../app/seed/cars.json ../../app/seed/vin_vds.json
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import manual
import wikiparse as wp

PAGES = ["Alfa Romeo", "Audi", "Bentley", "Chrysler", "Daewoo", "Daihatsu", "Fiat", "Ford", "GM", "Honda", "Hyundai",
         "Isuzu", "Jaguar", "KIA", "Land Rover", "Mazda", "Mercedes-Benz", "Mitsubishi", "Nissan", "Polestar",
         "Porsche", "Saab", "Smart", "Subaru", "Toyota", "Volkswagen", "Volvo"]

# Which catalogue brands a page speaks about (the first is the page's own brand).
GROUP = {
    "Toyota": ["Toyota", "Lexus", "Scion"], "Nissan": ["Nissan", "Infiniti", "Datsun"], "Honda": ["Honda", "Acura"],
    "Hyundai": ["Hyundai", "Genesis"], "KIA": ["Kia"], "Mazda": ["Mazda"], "Mitsubishi": ["Mitsubishi"],
    "Subaru": ["Subaru"], "Volvo": ["Volvo"], "Land Rover": ["Land Rover"], "Porsche": ["Porsche"],
    "Volkswagen": ["Volkswagen"], "Audi": ["Audi"], "Ford": ["Ford", "Lincoln", "Mercury"], "Jaguar": ["Jaguar"],
    "Polestar": ["Polestar"], "Smart": ["Smart"], "Saab": ["Saab"], "Daewoo": ["Daewoo", "Chevrolet"],
    "Fiat": ["Fiat", "Abarth"], "Alfa Romeo": ["Alfa Romeo"], "Chrysler": ["Chrysler", "Dodge", "Jeep", "Ram", "Plymouth"],
    "GM": ["Chevrolet", "GMC", "Buick", "Cadillac", "Pontiac", "Saturn", "Oldsmobile", "Hummer"],
    "Mercedes-Benz": ["Mercedes-Benz"], "Isuzu": ["Isuzu"], "Bentley": ["Bentley"], "Daihatsu": ["Daihatsu"],
    "Renault": ["Renault", "Dacia"], "PSA": ["Peugeot", "Citroen", "DS"], "Opel": ["Opel"],
}

# (page, heading, positions, fields, scope, table caption filter)
#   fields: m = model, e = engine, b = body, d = drive
#   scope: na = VINs in the North American format, intl = the rest, any = both
CONFIG: list[tuple[str, str, tuple[int, int], str, str, str | None]] = [
    ("Hyundai", "Model Line and Drive Type (position 4)", (4, 4), "m", "any", None),
    ("Hyundai", "Trim Level or Body Type (position 6)", (6, 6), "b", "any", None),
    ("Hyundai", "Body Style/Drive Wheels/Weight Class", (6, 6), "bd", "any", None),
    ("Hyundai", "Engine Type (position 8)", (8, 8), "e", "any", None),
    ("KIA", "Vehicle Line (position 4-5)", (4, 5), "m", "any", None),
    ("KIA", "Engine Type/Restraint (position 8)", (8, 8), "e", "any", None),
    ("KIA", "Vehicle Line (position 4)", (4, 4), "m", "any", None),
    ("KIA", "Body Style - Passenger Cars (position 6)", (6, 6), "b", "any", None),
    ("KIA", "Body Style/Drive Wheels/Weight Class", (6, 6), "bd", "any", None),
    ("KIA", "Engine Type (position 8)", (8, 8), "e", "any", None),
    ("Toyota", "Body Type & Drive Wheels", (4, 4), "bd", "na", None),
    ("Toyota", "Engine Type 2010-", (5, 5), "e", "na", None),
    ("Toyota", "Series", (7, 7), "md", "na", None),
    ("Toyota", "Series & Drive Wheels", (7, 7), "md", "na", None),
    ("Toyota", "Vehicle Line & Make", (8, 8), "m", "na", None),
    ("Toyota", "Vehicle Line, Make, & Body Style", (8, 8), "mb", "na", None),
    ("Toyota", "Engine Type 1996-2009", (5, 5), "e", "na", None),
    ("Toyota", "Vehicle Line", (8, 8), "m", "any", None),
    ("Toyota", "Body", (4, 4), "bd", "intl", None),
    ("Toyota", "Engine", (5, 5), "e", "intl", "Position 5"),
    ("Toyota", "Model/Platform", (8, 8), "m", "any", None),
    ("Volkswagen", "Position 5, Engine Type", (5, 5), "e", "na", None),
    ("Volkswagen", "Position 7-8, Model Line", (7, 8), "m", "any", None),
    ("Audi", "Position 5, Engine Type", (5, 5), "e", "na", None),
    ("Audi", "Position 7-8, Model Line", (7, 8), "m", "any", None),
    ("Porsche", "Position 4, Body Style", (4, 4), "b", "na", None),
    ("Porsche", "Position 5, Engine", (5, 5), "e", "na", None),
    ("Porsche", "Position 7-8, Vehicle Type Code", (7, 8), "m", "any", None),
    ("Nissan", "Engine codes for Passenger Cars 1981-2009", (4, 4), "e", "na", None),
    ("Nissan", "Engine codes for Multi-Purpose Passenger Vehicles & Light Duty Trucks 1981-2009", (4, 4), "e", "na", None),
    ("Nissan", "Engine codes for Passenger Cars 2010-", (4, 4), "e", "na", None),
    ("Nissan", "Engine codes for Electric Passenger Cars 2010-", (4, 4), "e", "na", None),
    ("Nissan", "Engine codes for Multi-Purpose Passenger Vehicles & Light Duty Trucks 2010-", (4, 4), "e", "na", None),
    ("Nissan", "Engine codes for Electric Multi-Purpose", (4, 4), "e", "na", None),
    ("Nissan", "Model Line", (5, 5), "m", "na", None),
    ("Nissan", "Model Change Number Code", (6, 6), "m", "na", None),
    ("Honda", "Model 2000-present Honda", (4, 6), "me", "any", None),
    ("Honda", "Model 2000-present Acura", (4, 6), "me", "any", None),
    ("Honda", "Model 1990-1999 Honda", (4, 6), "me", "any", None),
    ("Honda", "Model 1990-1999 Acura", (4, 6), "me", "any", None),
    ("Mazda", "Model Line (Pos. 4-5)", (4, 5), "m", "any", None),
    ("Mazda", "Body Style (Pos. 6-7)", (6, 7), "b", "na", None),
    ("Mazda", "Engine", (8, 8), "e", "na", None),
    ("Mitsubishi", "Model Line", (5, 5), "m", "na", None),
    ("Mitsubishi", "Engine", (8, 8), "e", "na", None),
    ("Subaru", "Line type", (4, 4), "m", "any", None),
    ("Subaru", "Body style", (5, 5), "b", "any", None),
    ("Subaru", "Engine type", (6, 6), "e", "any", None),
    ("Subaru", "Model", (7, 7), "m", "na", None),
    ("Volvo", "Position 4: Vehicle Code 1981-2009", (4, 4), "m", "any", None),
    ("Volvo", "Position 7: Vehicle Code 2010-", (7, 7), "md", "na", None),
    ("Volvo", "Position 6- 7: Engine Code 1981-2009", (6, 7), "e", "any", None),
    ("Volvo", "Position 4- 5: Engine Code 2010-", (4, 5), "e", "na", None),
    ("Land Rover", "Model Line", (4, 4), "m", "any", None),
    ("Land Rover", "Engine Type (All Models 1987-2016", (8, 8), "e", "na", None),
    ("Jaguar", "Model Line (Position 4)", (4, 4), "m", "na", None),
    ("Jaguar", "Model Line (Position 6-7)", (6, 7), "m", "any", None),
    ("Polestar", "Position 7: Vehicle Code", (7, 7), "m", "any", None),
    ("Polestar", "Position 4- 5: Engine or Motor Code", (4, 5), "e", "any", None),
    ("Smart", "Positions 6–7, Model within the series", (6, 7), "me", "any", None),
    ("Saab", "Positions 4, Model Line", (4, 4), "m", "any", None),
    ("Saab", "Position 8, Engine 1984-2011", (8, 8), "e", "any", None),
    ("Daewoo", "Position 4, Model Line", (4, 4), "m", "any", None),
    ("Daewoo", "Position 6, Body Style", (6, 6), "b", "any", None),
    ("Daewoo", "Position 8, Engine", (8, 8), "e", "any", None),
    ("Ford", "European body types", (4, 4), "b", "intl", None),
    ("Ford", "European models", (9, 9), "m", "intl", None),
    ("Mercedes-Benz", "Position 5, Body Style", (5, 5), "b", "na", None),
]

ALIASES = {
    "Kia": {"Optima": "K5", "Forte": "Cerato", "Sedona": "Carnival", "Rondo": "Carens", "Cee'd": "Ceed", "cee'd": "Ceed",
            "Pro_cee'd": "ProCeed", "Borrego": "Mohave"},
    "Hyundai": {"Elantra GT": "i30", "Elantra Touring": "i30", "Tiburon": "Coupe", "XG300": "XG", "XG350": "XG",
                "Elantra Coupe": "Elantra", "Santa Fe Sport": "Santa Fe", "Santa Fe XL": "Santa Fe", "Kona Electric": "Kona Electric"},
    "Mitsubishi": {"Montero Sport": "Pajero Sport", "Montero": "Pajero", "Outlander Sport": "ASX", "Mirage G4": "Attrage",
                   "Mirage": "Space Star", "Lancer Evolution": "Lancer Evolution", "i-MiEV": "i-MiEV"},
    "Honda": {"Fit": "Jazz", "Civic Type R": "Civic"},
    "Mazda": {"Mazda2": "2", "Mazda3": "3", "Mazda5": "5", "Mazda6": "6", "Mazda 2": "2", "Mazda 3": "3", "Mazda 5": "5",
              "Mazda 6": "6", "MX5": "MX-5", "Miata": "MX-5", "Protegé": "Protege"},
    "Land Rover": {"LR2": "Freelander", "LR3": "Discovery", "LR4": "Discovery", "Evoque": "Range Rover Evoque",
                   "Velar": "Range Rover Velar", "Discovery Sport": "Discovery Sport", "Range Rover Sport": "Range Rover Sport"},
    "Volkswagen": {"Rabbit": "Golf", "GTI": "Golf", "Golf R": "Golf", "Golf SportWagen": "Golf", "Golf Alltrack": "Golf",
                   "Jetta Sportwagen": "Golf", "CC": "Passat CC", "New Beetle": "Beetle", "Atlas Cross Sport": "Atlas Cross Sport"},
    "Toyota": {"Corolla iM": "Auris", "Scion iM": "Auris", "Yaris iA": "Yaris", "Prius V": "Prius+", "Prius Prime": "Prius",
               "Prius Plug-in": "Prius", "Prius C": "Yaris", "Supra": "GR Supra"},
    "Subaru": {"Crosstrek": "XV", "Outback Sport": "Impreza", "Tribeca": "B9 Tribeca"},
    "Nissan": {"Rogue": "X-Trail", "Rogue Sport": "Qashqai", "Versa Note": "Note"},
    "Volvo": {"XC40 Recharge": "XC40", "C40 Recharge": "C40", "EC40": "C40", "EX40": "EX40"},
    "Ford": {"Escape": "Kuga"},
    "Chevrolet": {"Aveo5": "Aveo", "Bolt": "Bolt EV"},
}

BODY_WORDS = [
    (r"pick-?up|crew cab|double cab|regular cab|supercab|extended cab|access cab|king cab", "pickup"),
    (r"convertible|cabrio|roadster|spyder|spider", "cabrio"),
    (r"station wagon|estate|sport ?wagon|touring wagon|avant|variant|sportbrake|tourer\b", "wagon"),
    (r"minivan|\bmpv\b|multi[- ]purpose vehicle", "minivan"),
    (r"\bsuv\b|sport utility|\bsav\b|crossover|4dr wagon|wagon 4x|wagon fwd|wagon awd", "crossover"),
    (r"coupe|coupé|2-door|2dr\b|2 door", "coupe"),
    (r"liftback", "liftback"),
    (r"hatchback|3-door|5-door|3dr\b|5dr\b|hatch\b", "hatch"),
    (r"sedan|saloon|4-door|4dr\b|4 door", "sedan"),
    (r"\bvan\b|panel van|cargo", "van"),
]
DRIVE_WORDS = [(r"\bawd\b|4wd|4x4|4matic|quattro|all[- ]wheel|xdrive|4motion|four[- ]wheel", "AWD"),
               (r"\brwd\b|rear[- ]wheel|\b2wd rwd\b", "RWD"), (r"\bfwd\b|front[- ]wheel", "FWD")]


def years(seg: str) -> tuple[int | None, int | None] | None:
    def y2(s: str) -> int:
        n = int(s)
        return n if n > 1900 else (1900 + n if n >= 50 else 2000 + n)
    for pat in (r"(?<!\d)((?:19|20)\d\d)\s*[-–]\s*((?:19|20)\d\d)(?!\d)", r"'(\d\d)\s*[-–]\s*'(\d\d)(?!\d)",
                r"(?<![\d.])(\d\d)\s*[-–]\s*(\d\d)(?![\d.])"):
        m = re.search(pat, seg)
        if m:
            a, b = y2(m.group(1)), y2(m.group(2))
            if 1950 <= a <= b <= 2040:
                return a, b
    for pat in (r"(?<!\d)((?:19|20)\d\d)\s*[-–]\s*(?![\d'])", r"'(\d\d)\s*[-–]\s*(?![\d'])", r"(?<![\d.])(\d\d)\s*[-–](?=\s*[),\]]|\s*$)"):
        m = re.search(pat, seg)
        if m:
            a = y2(m.group(1))
            if 1950 <= a <= 2040:
                return a, None
    m = re.search(r"(?<![\d.])(?:'(\d\d)|((?:19|20)\d\d))(?![\d.])", seg)
    if m:
        a = y2(m.group(1) or m.group(2))
        if 1950 <= a <= 2040:
            return a, a
    return None


def split0(s: str) -> list[str]:
    """Split on commas, semicolons and slashes that are not inside brackets."""
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in ",;/" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


class Models:
    def __init__(self, cars: list[dict]):
        self.by_brand: dict[str, set[str]] = {}
        for c in cars:
            self.by_brand.setdefault(c["brand"], set()).add(c["model"])

    def pattern(self, brand: str, model: str, prefixed: bool) -> str:
        b = re.escape(brand)
        m = re.escape(model).replace(r"\ ", r"[\s-]?")
        if re.fullmatch(r"\d{1,2}", model):  # Mazda 3: only with the brand in front
            return rf"(?<![\w-]){b}\s?{m}(?![\w])"
        tail = r"(?=\d{2,3}[a-zA-Z]{0,2}\b|[\s,;)/\]]|$)" if re.fullmatch(r"[A-Z]{2,3}", model) else r"(?![\w])"
        return rf"(?<![\w-]){b}\s+{m}{tail}" if prefixed else rf"(?<![\w-]){m}{tail}"

    def find(self, group: list[str], text: str) -> list[tuple[str, str, int, int]]:
        """(brand, model, start, end) mentions, longest names first, without overlaps."""
        for brand in group:
            for a, b in sorted(ALIASES.get(brand, {}).items(), key=lambda kv: -len(kv[0])):
                if a.lower() in b.lower() and b.lower() in text.lower():
                    continue  # "Evoque" inside "Range Rover Evoque" is already the full name
                text = re.sub(rf"(?<![\w-]){re.escape(a)}(?![\w])", f"\u0001{brand}\u0002{b}\u0003", text)
        hits: list[tuple[str, str, int, int]] = []
        taken: list[tuple[int, int]] = []
        for m in re.finditer("\u0001([^\u0002]*)\u0002([^\u0003]*)\u0003", text):
            hits.append((m.group(1), m.group(2), m.start(), m.end()))
            taken.append((m.start(), m.end()))
        names = sorted(((b, mo) for b in group for mo in self.by_brand.get(b, ())), key=lambda t: -len(t[1]))
        for prefixed in (True, False):  # "Dacia Logan" is a Dacia even though Renault also sold a Logan
            for brand, model in names:
                for m in re.finditer(self.pattern(brand, model, prefixed), text, flags=re.I if len(model) > 3 else 0):
                    if any(not (m.end() <= s or m.start() >= e) for s, e in taken):
                        continue
                    hits.append((brand, model, m.start(), m.end()))
                    taken.append((m.start(), m.end()))
        return sorted(hits, key=lambda h: h[2]), text


def engine(text: str) -> dict:
    t = text.lower()
    out: dict = {}
    m = re.search(r"(\d{3,4})\s*cc", t) or re.search(r"(\d\.\d)\s*(?:-?\s*)?(?:l\b|liter|litre|ltr)", t)
    if m:
        v = float(m.group(1))
        out["cc"] = round(v if v > 100 else v * 1000)
    m = re.search(r"(\d{2,4})\s*(?:hp|bhp|ps)\b", t)
    if m:
        out["hp"] = int(m.group(1))
    electric = bool(re.search(r"electric motor|\bev\b|kwh|electric drive|motor \(", t))
    if "fuel cell" in t or "hydrogen" in t:
        out["fuel"] = "hydrogen"
    elif "cc" in out and (electric or "hybrid" in t):
        out["fuel"] = "hybrid"
    elif electric and "cc" not in out:
        out["fuel"] = "electric"
    elif re.search(r"diesel|tdi\b|crdi|tdci|d-4d|\bdci\b|\bhdi\b|turbodiesel|\bd4d\b|bluetec|\bcdi\b", t):
        out["fuel"] = "diesel"
    elif "cc" in out:
        out["fuel"] = "petrol"
    return out


def body_drive(text: str) -> dict:
    t = text.lower()
    out = {}
    for pat, b in BODY_WORDS:
        if re.search(pat, t):
            out["body"] = b
            break
    for pat, d in DRIVE_WORDS:
        if re.search(pat, t):
            out["drive"] = d
            break
    return out


def gen_hint(seg: str, model_end: int) -> str | None:
    s = seg[model_end:model_end + 40]
    m = re.search(r"\[([A-Z0-9]{2,5})\d?\]|\b(Mk ?\d|Mark (?:I{1,3}|IV|V|VI{0,3}|\d))\b|\(([A-Z]{1,2}\d{1,3}[A-Z]?)\)", s)
    if not m:
        return None
    g = next(x for x in m.groups() if x)
    roman = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8}
    mm = re.match(r"Mark (\S+)", g)
    if mm:
        g = "Mk" + str(roman.get(mm.group(1), mm.group(1)))
    return g.replace(" ", "")


def items_for(desc: str, group: list[str], models: Models, fields: str) -> list[dict]:
    hits, text = models.find(group, desc)
    item: dict = {"t": re.sub("\u0001[^\u0002]*\u0002([^\u0003]*)\u0003", r"\1", desc)[:160]}
    ms = []
    if hits:
        # a model's years are the first year pattern after it, before the next model mention
        for i, (b, mo, s, e) in enumerate(hits):
            nxt = hits[i + 1][2] if i + 1 < len(hits) else len(text)
            seg = text[e:nxt]
            part_end = next((i for i in range(e, len(text)) if text[i] in ",;" and text[:i].count("(") <= text[:i].count(")")), len(text))
            y = years(seg) or years(text[e:part_end]) or (years(text) if len(hits) == 1 else None)
            g = gen_hint(text, e)
            row = [b, mo, y[0] if y else None, y[1] if y else None]
            if g:
                row.append(g)
            if row not in ms:
                ms.append(row)
        item["m"] = ms
    elif "m" in fields:
        return []
    clean = re.sub("\u0001[^\u0002]*\u0002([^\u0003]*)\u0003", r"\1", text)
    if not ms:
        y = years(clean)
        if y:
            item["y"] = list(y)
    if "e" in fields:
        item.update(engine(clean))
    if "b" in fields or "d" in fields:
        bd = body_drive(clean)
        if "b" not in fields:
            bd.pop("body", None)
        if "d" not in fields and "drive" in bd and "m" not in fields:
            bd.pop("drive", None)
        item.update(bd)
    if "d" in fields and "drive" not in item:
        item.update({k: v for k, v in body_drive(clean).items() if k == "drive"})
    return [item]


def fetch(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for p in PAGES:
        title = f"Vehicle_Identification_Numbers_(VIN_codes)/{p.replace(' ', '_')}/VIN_Codes"
        url = "https://en.wikibooks.org/w/index.php?action=raw&title=" + urllib.parse.quote(title)
        req = urllib.request.Request(url, headers={"User-Agent": "autowise-vin-tables/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310
            (out / f"{p.replace(' ', '_')}.wiki").write_bytes(r.read())
        print("ok", p)


def build(src: Path, cars_path: Path, out_path: Path) -> None:
    cars = json.loads(cars_path.read_text())
    models = Models(cars)
    sections: list[dict] = []
    for page, heading, pos, fields, scope, caption in CONFIG:
        text = (src / f"{page.replace(' ', '_')}.wiki").read_text()
        body = wp.find(text, heading)
        if caption:
            body = "\n".join(t for t in re.findall(r"\{\|.*?\n\|\}", body, flags=re.S) if caption.lower() in t.lower())
        group = GROUP[page]
        codes: dict[str, list] = {}
        width = pos[1] - pos[0] + 1
        for code, desc in wp.entries(body):
            if len(code) != width:
                continue
            for it in items_for(desc, group, models, fields):
                if it not in codes.setdefault(code, []):
                    codes[code].append(it)
        codes = {k: v for k, v in codes.items() if v}
        sections.append({"brands": group, "pos": list(pos), "f": fields, "scope": scope, "src": f"{page}: {heading}",
                         "codes": codes})
        print(f"{page:12} {heading[:55]:55} {len(codes):4} codes")
    for sec in manual.SECTIONS:
        group = GROUP.get(sec["page"], [sec["page"]])
        codes = {}
        width = sec["pos"][1] - sec["pos"][0] + 1
        for code, descs in sec["codes"].items():
            assert len(code) == width, (sec["src"], code)
            for desc in descs if isinstance(descs, list) else [descs]:
                codes.setdefault(code, []).extend(items_for(desc, group, models, sec["f"]))
        miss = [c for c, v in codes.items() if not v]
        if miss:
            print("  unmatched manual codes:", sec["src"], miss)
        codes = {k: v for k, v in codes.items() if v}
        sections.append({"brands": group, "pos": sec["pos"], "f": sec["f"], "scope": sec["scope"], "src": sec["src"],
                         "wmi": sec.get("wmi"), "codes": codes})
        print(f"manual       {sec['src'][:55]:55} {len(codes):4} codes")
    data = {"license": "Code tables derived from Wikibooks 'Vehicle Identification Numbers (VIN codes)', CC BY-SA 4.0, "
                       "plus AutoWise's own tables; this file is shared under CC BY-SA 4.0.",
            "sections": [{k: v for k, v in s.items() if v is not None} for s in sections]}
    out_path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print("written", out_path, out_path.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(Path(sys.argv[2]))
    else:
        build(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
