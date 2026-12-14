"""Adds more engines and gearboxes to generations that already exist, copying what an engine does not change
(dimensions, clearance, boot, depreciation, and the tank from a sibling of the same kind of fuel) from the
generation's existing modifications. Then runs add_modifications.py on the full rows.

Usage: python add_variants.py ../../app/seed/cars.json ../../app/seed/models.json variants.txt [...]

Row: brand|model|generation|name|from|to|ref|fuel|cc|hp|nm|transmission|tt|drive|0-100|vmax|cons|battery|price
(same codes as add_modifications.py; '-' = no data). The generation must already be in the catalogue."""
import json
import os
import subprocess
import sys
import tempfile

cars_path, models_path, *files = sys.argv[1:]
cars = json.load(open(cars_path, encoding="utf-8"))
gens = {}
for c in cars:
    gens.setdefault((c["brand"], c["model"], c["generation"]), []).append(c)
FUEL = {"p": "petrol", "d": "diesel", "h": "hybrid", "e": "electric"}
v = lambda x: "-" if x is None else str(x)
out, errors = [], []
for f in files:
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        if len(p) != 19:
            errors.append(f"{f}:{n} полів {len(p)}: {line[:60]}"); continue
        b, m, g, name, yf, yt, ref, fuel, cc, hp, nm, tr, tt, drive, acc, vmax, cons, battery, price = p
        if fuel == "h" and cons not in ("", "-") and float(cons) < 1:
            cons = "1.0"  # a plug-in hybrid's official figure can be below 1 l/100 km; the catalogue keeps 1.0 as the floor
        sib = gens.get((b, m, g))
        if not sib:
            errors.append(f"{f}:{n} немає покоління {b} {m} {g}"); continue
        same = [s for s in sib if s["fuel"] == FUEL.get(fuel)] or [s for s in sib if (s["fuel"] == "electric") == (fuel == "e")] or sib
        s = same[0]
        tank = "-" if fuel == "e" else v(next((x["tank"] for x in same if x["tank"]), None) or next((x["tank"] for x in sib if x["tank"]), None))
        out.append("|".join([b, m, g, name, yf, yt, ref, fuel, cc, hp, nm, tr, tt, drive, acc, vmax, cons, tank, battery,
                             v(s["length"]), v(s["width"]), v(s["height"]), v(s["wheelbase"]), v(s["clearance"]), v(s["trunk"]), price,
                             v(s["depreciation"])]))
if errors:
    print("\n".join(errors)); sys.exit(1)
with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as t:
    t.write("\n".join(out) + "\n")
try:
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "add_modifications.py"), cars_path, models_path, t.name])
finally:
    os.unlink(t.name)
sys.exit(r.returncode)
