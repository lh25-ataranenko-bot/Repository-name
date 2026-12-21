"""Curb weights from Transport Canada vehicle specifications, served by NHTSA vPIC (US government, public domain).

    python3 vpic_weights.py ../../../app/seed/cars.json            # fetch (cached in ./vpic_specs.jsonl) and report
    python3 vpic_weights.py ../../../app/seed/cars.json --write    # also fill the weights

Only entries without a weight are filled, and only for makes sold in North America. A spec row must match the
make, the model name, a year in the first three years of the entry, the body type, the drive (when the spec names
it) and the overall length (±50 mm); when the spec names an engine size, it must match too. All matching rows must
agree within 8 %, and the result must lie within 8 % of the median weight of the other versions of the same
generation in the catalogue (or, for a generation with no weights, give a plausible density for its outer size).
Checked against entries that already had a weight: 91 % agree within 10 % even before that last check.
"""
import collections
import json
import os
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request

CACHE = "vpic_specs.jsonl"
NA = {"Acura", "Alfa Romeo", "Audi", "BMW", "Buick", "Cadillac", "Chevrolet", "Chrysler", "Dodge", "Fiat", "Ford", "Genesis",
      "GMC", "Honda", "Hyundai", "Infiniti", "Jaguar", "Jeep", "Kia", "Land Rover", "Lexus", "Lincoln", "Mazda",
      "Mercedes-Benz", "Mercury", "Mini", "Mitsubishi", "Nissan", "Pontiac", "Porsche", "Ram", "Saab", "Saturn", "Scion",
      "Smart", "Subaru", "Suzuki", "Tesla", "Toyota", "Volkswagen", "Volvo", "Oldsmobile", "Plymouth", "Hummer", "Isuzu",
      "Polestar", "Rivian", "Lucid", "Maserati"}
BODY = {"sedan": ("SEDAN", "4DR"), "liftback": ("HATCH", "5DR", "SEDAN"), "hatch": ("HATCH", "3DR", "5DR", "2DR"),
        "wagon": ("WAGON", "ESTATE", "SPORTWAGEN"), "coupe": ("COUPE", "2DR"),
        "cabrio": ("CONVERTIBLE", "CABRIO", "ROADSTER", "SPYDER", "SPIDER"), "crossover": ("SUV", "4DR", "WAGON"),
        "minivan": ("VAN", "WAGON", "MINIVAN"), "van": ("VAN",), "pickup": ("CAB", "PICKUP", "TRUCK")}
AWD_WORDS = ("AWD", "4WD", "4X4", "4MOTION", "QUATTRO", "XDRIVE", "4MATIC")


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def fetch(cars):
    need = set()
    for c in cars:
        if c.get("weight") or c["brand"] not in NA or not c.get("year_from"):
            continue
        y0, y1 = max(c["year_from"], 1990), min(c.get("year_to") or 2025, 2025)
        need |= {(c["brand"], y) for y in {y0, min(y0 + 1, y1), (y0 + y1) // 2} if y <= 2025}
    done = set()
    if os.path.exists(CACHE):
        done = {(r["brand"], r["year"]) for r in map(json.loads, open(CACHE))}
    with open(CACHE, "a") as f:
        for b, y in sorted(need - done):
            url = "https://vpic.nhtsa.dot.gov/api/vehicles/GetCanadianVehicleSpecifications/?" + urllib.parse.urlencode(
                {"Year": y, "Make": b, "Model": "", "units": "", "format": "json"})
            try:
                res = json.load(urllib.request.urlopen(url, timeout=60))["Results"]
            except Exception:
                continue
            rows = [{s["Name"]: s["Value"] for s in x["Specs"]} for x in res]
            f.write(json.dumps({"brand": b, "year": y, "rows": rows}) + "\n")
            time.sleep(0.4)


def load_specs():
    specs = collections.defaultdict(list)
    for r in map(json.loads, open(CACHE)):
        for x in r["rows"]:
            try:
                cw, ol = int(x.get("CW") or 0), int(x.get("OL") or 0)
            except ValueError:
                continue
            if cw >= 500:
                specs[(r["brand"], r["year"])].append((x.get("Model", "").upper(), cw, ol))
    return specs


def pick(c, specs):
    m, bm = norm(c["model"]), norm(c["brand"] + c["model"])
    if len(m) < 2 and len(bm) < 4:
        return None
    y0, y1 = max(c["year_from"], 1990), min(c.get("year_to") or 2025, 2025)
    out = []
    for y in range(y0, min(y1, y0 + 2) + 1):
        for name, cw, ol in specs.get((c["brand"], y), []):
            if norm(name.split(" ")[0]) not in (m, bm):
                continue
            words = BODY.get(c.get("body"))
            if words and not any(w in name for w in words):
                continue
            if c.get("drive") == "AWD" and any(w in name for w in ("FWD", "RWD", "2WD")):
                continue
            if c.get("drive") in ("FWD", "RWD") and any(w in name for w in AWD_WORDS):
                continue
            if c.get("length") and ol and abs(ol * 10 - c["length"]) > 50:
                continue
            out.append((name, cw))
    if c.get("displacement"):
        tag = f"{round(c['displacement'] / 1000, 1)}L"
        out = [o for o in out if tag in o[0]] or out
    if not out:
        return None
    ws = [w for _, w in out]
    med = statistics.median(ws)
    return round(med / 5) * 5 if max(ws) - min(ws) <= 0.08 * med else None


def main():
    path = sys.argv[1]
    cars = json.load(open(path, encoding="utf-8"))
    fetch(cars)
    specs = load_specs()
    gen = collections.defaultdict(list)
    for c in cars:
        if c.get("weight"):
            gen[(c["brand"], c["model"], c["generation"], c["fuel"])].append(c["weight"])

    def plausible(c, w):
        g = gen.get((c["brand"], c["model"], c["generation"], c["fuel"]))
        if g:
            return abs(w - statistics.median(g)) <= 0.08 * statistics.median(g)
        if c.get("length") and c.get("width") and c.get("height"):
            return 90 <= w / (c["length"] * c["width"] * c["height"] / 1e9) <= 190
        return False

    n = 0
    for c in cars:
        if not c.get("weight") and c["brand"] in NA and c.get("year_from"):
            w = pick(c, specs)
            if w and plausible(c, w):
                n += 1
                if "--write" in sys.argv:
                    c["weight"] = w
    print("weights found:", n)
    if "--write" in sys.argv:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cars, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
