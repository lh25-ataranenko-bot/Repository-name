"""Appends modifications to cars.json from pipe-separated rows (one per line, '#' starts a comment).

Usage: python add_modifications.py ../../app/seed/cars.json ../../app/seed/models.json rows.txt [...]

Row: brand|model|generation|name|from|to|ref|fuel|cc|hp|nm|transmission|tt|drive|0-100|vmax|cons|tank|battery|L|W|H|wb|clearance|trunk|price|dep
fuel p petrol, d diesel, h hybrid, e electric, y hydrogen; tt a auto, r robot, c cvt, m manual, e reducer; drive F/R/A;
'-' or empty = no data; 'to' empty = still in production. New rows are 'unverified'; describe them with
propagate.py (generation already described) or describe_generations.py (new generation)."""
import datetime
import json
import re
import sys
import unicodedata

cars_path, models_path, *files = sys.argv[1:]
cars = json.load(open(cars_path, encoding="utf-8"))
directory = {(m["brand"], m["name"]): m for m in json.load(open(models_path, encoding="utf-8"))["models"]}
FUEL = {"p": "petrol", "d": "diesel", "h": "hybrid", "e": "electric", "y": "hydrogen"}
TT = {"a": "auto", "r": "robot", "c": "cvt", "m": "manual", "e": "reducer"}
DRIVE = {"F": "FWD", "R": "RWD", "A": "AWD"}
RNG = dict(displacement=(500, 9000), hp=(18, 2500), torque=(30, 3600), acc=(1.8, 30), vmax=(80, 500), cons_pass=(1, 40), tank=(10, 200),
           battery=(5, 250), length=(2000, 7000), width=(1200, 2600), height=(1000, 2500), wheelbase=(1500, 4500), clearance=(80, 400),
           trunk=(0, 20000), price=(500, 5_000_000), depreciation=(0, 0.6))
H2_RNG = dict(cons_pass=(0.5, 3), tank=(2, 12))
TR = dict(zip("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя", ["a","b","v","h","g","d","e","ie","zh","z","y","i","i","i","k","l","m","n","o","p","r","s","t","u","f","kh","ts","ch","sh","shch","","iu","ia"]))


def slug(*parts):
    s = "".join(TR.get(ch, ch) for ch in " ".join(parts).lower().replace("·", " "))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:110]


slugs = {c["slug"] for c in cars}
keys = {(c["brand"], c["model"], c["generation"], c["name"]) for c in cars}
order = list(cars[0].keys())
today = datetime.date.today().isoformat()
added, errors = 0, []
for f in files:
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        if len(p) != 27:
            errors.append(f"{f}:{n} полів {len(p)}: {line[:60]}")
            continue
        num = lambda v, t=float: None if v in ("", "-") else t(v)
        brand, model, gen, name = p[:4]
        d = directory.get((brand, model))
        if d is None:
            errors.append(f"{f}:{n} немає в довіднику: {brand} {model}")
            continue
        try:
            c = dict(brand=brand, model=model, generation=gen, name=name, year_from=int(p[4]), year_to=num(p[5], int), year_ref=int(p[6]),
                     body=d["body"], fuel=FUEL[p[7]], engine_code=None, displacement=num(p[8], int), hp=num(p[9], int), torque=num(p[10], int),
                     transmission=p[11] or None, trans_type=TT[p[12]], drive=DRIVE[p[13]], acc=num(p[14]), vmax=num(p[15], int),
                     cons_pass=num(p[16]), cons_real=None, tank=num(p[17]), battery=num(p[18]), length=num(p[19], int), width=num(p[20], int),
                     height=num(p[21], int), wheelbase=num(p[22], int), clearance=num(p[23], int), trunk=num(p[24], int),
                     ncap=None, ncap_year=None, airbags=None, assists=[], comfort=None, reliability=None, reliability_confidence=None,
                     maint_per_year=None, repair_per_year=None, depreciation=num(p[26]), liquidity=None, price=num(p[25]),
                     source="Довідник AutoWise: основні характеристики (не перевірено)", updated_at=today, status="unverified", issues=[])
        except (KeyError, ValueError) as e:
            errors.append(f"{f}:{n} {brand} {model}: {e!r}")
            continue
        if c["year_from"] < 1990 <= (c["year_to"] or 9999):  # the catalogue covers production from 1990
            c["year_from"] = 1990
        c["slug"] = slug(brand, model, gen, name)
        rng = {**RNG, **H2_RNG} if c["fuel"] == "hydrogen" else RNG  # hydrogen: kg tank, kg/100 km
        bad = [f"{k}={c[k]}" for k, (lo, hi) in rng.items() if c[k] is not None and not lo <= c[k] <= hi]
        if c["year_from"] < 1990 or not c["year_from"] <= c["year_ref"] <= (c["year_to"] or 2027) or (c["year_to"] and c["year_to"] < c["year_from"]):
            bad.append("роки")
        if c["fuel"] == "electric" and (not c["battery"] or c["tank"]):
            bad.append("електро: батарея/бак")
        if c["fuel"] in ("petrol", "diesel", "hybrid") and (c["cons_pass"] or 0) > 25:
            bad.append("витрата")
        if c["slug"] in slugs or (brand, model, gen, name) in keys:
            bad.append("дублікат")
        if bad:
            errors.append(f"{f}:{n} {brand} {model} {name}: {', '.join(bad)}")
            continue
        slugs.add(c["slug"])
        keys.add((brand, model, gen, name))
        cars.append({k: c.get(k) for k in order})
        added += 1
if errors:
    print("\n".join(errors))
    sys.exit(1)
json.dump(cars, open(cars_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added", added, "total", len(cars))
