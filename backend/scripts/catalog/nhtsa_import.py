"""Owners' complaints and recalls from NHTSA, matched to catalogue generations.

    python3 nhtsa_import.py cars.json nhtsa_models.jsonl nhtsa_records.jsonl            # report
    python3 nhtsa_import.py cars.json nhtsa_models.jsonl nhtsa_records.jsonl --write    # stats + reliability

Input comes from import/nhtsa_fetch.py (US government open data, public domain).

Matching: NHTSA model names to catalogue models of the same make (exact, the same name plus a body or hybrid suffix,
or the trim names of BMW, Mercedes-Benz and Lexus such as 328I or C300); a model year belongs to the generation on
sale that year. A year covered by two generations of the model is left out unless one of them is the US version.

Output, per generation with at least MIN_COMPLAINTS complaints:
  * app/seed/nhtsa_stats.json: number of complaints, model years, share by system, crashes and fires, recalls;
  * reliability: complaints only count what owners reported, without sales numbers, so they say nothing about how
    often a car fails. What they do show is where problems concentrate: a generation whose complaints are mostly
    about the engine and transmission has a weaker powertrain than one whose complaints are about the radio. The
    index moves by at most -6..+3 points by that share against the catalogue median, and confidence «низька» becomes
    «середня» with 100+ complaints. Verified rows are never touched, nor electric ones (their drive faults
    are filed under the electrical system, so the share says nothing).
"""
import collections
import json
import os
import re
import statistics
import sys

MIN_COMPLAINTS = 30
SUFFIX = {"HYBRID", "PLUGINHYBRID", "PHEV", "ENERGI", "SPORTWAGEN", "WAGON", "COUPE", "CONVERTIBLE", "SEDAN",
          "HATCHBACK", "SPORTBACK", "AWD", "4WD", "ALLTRACK", "CROSSOVER", "SPORT", "PRIME"}
POWERTRAIN = ("ENGINE", "POWER TRAIN", "FUEL/PROPULSION SYSTEM", "ENGINE AND ENGINE COOLING", "HYBRID PROPULSION SYSTEM")
MAKE = {"Mercedes-Benz": "MERCEDES-BENZ", "Land Rover": "LAND ROVER", "Alfa Romeo": "ALFA ROMEO", "Mini": "MINI"}


def squash(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def trim_pattern(brand, model):
    """BMW 3 Series -> 3xx trims, Mercedes C-Class -> C300, Lexus RX -> RX 350."""
    m = re.fullmatch(r"(\d) Series", model)
    if brand == "BMW" and m:
        return re.compile(rf"^{m.group(1)}\d\d[A-Z]*( |$)")
    m = re.fullmatch(r"([A-Z]{1,3})-Class", model)
    if brand == "Mercedes-Benz" and m:
        return re.compile(rf"^{m.group(1)}\s?\d{{2,3}}[A-Z]*( |$)|^{m.group(1)}-CLASS")
    if brand == "Mercedes-Benz" and re.fullmatch(r"G[A-Z]{1,2}", model):
        return re.compile(rf"^{model.upper()}\s?\d{{2,3}}[A-Z]*( |$)|^{model.upper()}-CLASS")
    if brand == "Lexus" and re.fullmatch(r"[A-Z]{2}", model):
        return re.compile(rf"^{model}\s?\d{{3}}[A-Z]*( |$)")
    return None


def model_matches(brand, model, nhtsa):
    a, b = squash(model), squash(nhtsa)
    if a == b or (b.startswith(a) and b[len(a):] in SUFFIX):
        return True
    p = trim_pattern(brand, model)
    return bool(p and p.match(nhtsa.upper()))


def generations(cars):
    gens = collections.defaultdict(lambda: collections.defaultdict(list))
    for c in cars:
        gens[(c["brand"], c["model"])][c["generation"]].append(c)
    return gens


def gen_for_year(gens_of_model, year):
    hit = [g for g, rows in gens_of_model.items()
           if any((r["year_from"] or 9999) <= year <= (r["year_to"] or 2026) for r in rows)]
    us = [g for g in hit if "США" in g or "US" in g]
    return (us or hit)[0] if len(us or hit) == 1 else None


def match_all(cars, models_path):
    """(NHTSA make, NHTSA model, model year, (brand, model, generation)) for every match."""
    gens = generations(cars)
    by_make = collections.defaultdict(set)
    for b, m in gens:
        by_make[MAKE.get(b, b.upper())].add((b, m))
    out = []
    for line in open(models_path):
        r = json.loads(line)
        for nm in r["models"]:
            hits = [(b, m) for b, m in by_make.get(r["make"], ()) if model_matches(b, m, nm)]
            if len(hits) != 1:
                continue
            b, m = hits[0]
            g = gen_for_year(gens[(b, m)], r["year"])
            if g:
                out.append((r["make"], nm, r["year"], (b, m, g)))
    return out


def main():
    cars_p, models_p, records_p = sys.argv[1:4]
    cars = json.load(open(cars_p, encoding="utf-8"))
    gens = generations(cars)
    where = {(mk, nm, y): key for mk, nm, y, key in match_all(cars, models_p)}
    agg = collections.defaultdict(lambda: {"complaints": 0, "years": set(), "systems": collections.Counter(),
                                           "crash": 0, "fire": 0, "powertrain": 0, "recalls": {}, "pages": set()})
    for line in open(records_p):
        r = json.loads(line)
        key = where.get((r["make"], r["model"], r["year"]))
        if not key:
            continue
        a = agg[key]
        a["years"].add(r["year"])
        a["pages"].add(f"https://www.nhtsa.gov/vehicle/{r['year']}/{r['make']}/{r['model']}".replace(" ", "%20"))
        for c in r["complaints"]:
            a["complaints"] += 1
            a["crash"] += c["crash"]
            a["fire"] += c["fire"]
            systems = {p.split(":")[0].strip() for p in c["components"].split(",") if p.strip()}
            a["systems"].update(systems)
            a["powertrain"] += bool(systems & set(POWERTRAIN))  # once per complaint, whatever it lists
        for rc in r["recalls"]:
            if rc["id"]:
                a["recalls"][rc["id"]] = {"id": rc["id"], "component": rc["component"] or "", "year": r["year"],
                                          "consequence": rc["consequence"]}
    stats = {}
    for (b, m, g), a in agg.items():
        if a["complaints"] < MIN_COMPLAINTS and not a["recalls"]:
            continue
        n = a["complaints"]
        pt = a["powertrain"]
        stats[f"{b}|{m}|{g}"] = {
            "complaints": n, "years": [min(a["years"]), max(a["years"])], "crash": a["crash"], "fire": a["fire"],
            "powertrain_share": round(pt / n, 3) if n else None,
            "systems": [[k, v] for k, v in a["systems"].most_common(6)],
            "recalls": sorted(a["recalls"].values(), key=lambda x: (x["year"], x["id"]))[:12],
            "recalls_total": len(a["recalls"]),
            "page": sorted(a["pages"])[len(a["pages"]) // 2],
        }
    shares = [s["powertrain_share"] for s in stats.values() if s["complaints"] >= MIN_COMPLAINTS]
    median = statistics.median(shares) if shares else 0
    changed = collections.Counter()
    out = None
    if "--write" in sys.argv and len(sys.argv) > sys.argv.index("--write") + 1:
        out = sys.argv[sys.argv.index("--write") + 1]
    # re-running must not stack the correction: take back the one a previous run applied
    previous = json.load(open(out, encoding="utf-8")) if out and os.path.exists(out) else {}
    for key, s in previous.items():
        b, m, g = key.split("|", 2)
        for c in gens.get((b, m), {}).get(g, []):
            if (s.get("reliability_delta") and c.get("status") != "verified" and c.get("reliability") is not None
                    and c.get("fuel") != "electric"):
                c["reliability"] = max(5, min(98, c["reliability"] - s["reliability_delta"]))
    for key, s in stats.items():
        if s["complaints"] < MIN_COMPLAINTS:
            continue
        delta = max(-6, min(3, round((median - s["powertrain_share"]) * 25)))
        s["reliability_delta"] = delta
        b, m, g = key.split("|", 2)
        for c in gens[(b, m)][g]:
            if c.get("status") == "verified" or c.get("reliability") is None:
                continue
            if delta and c.get("fuel") != "electric":  # EV drive faults are filed under the electrical system
                c["reliability"] = max(5, min(98, c["reliability"] + delta))
                changed["reliability"] += 1
            if s["complaints"] >= 100 and c.get("reliability_confidence") == "низька":
                c["reliability_confidence"] = "середня"
                changed["confidence"] += 1
    rows = sum(len(gens[tuple(k.split("|", 2)[:2])][k.split("|", 2)[2]]) for k in stats)
    print(f"generations: {len(stats)}, entries: {rows}, complaints: {sum(s['complaints'] for s in stats.values())}, "
          f"recalls: {sum(s['recalls_total'] for s in stats.values())}, powertrain share median {median:.3f}, "
          f"changed: {dict(changed)}")
    if "--write" in sys.argv:
        with open(out or "nhtsa_stats.json", "w", encoding="utf-8") as f:
            f.write("{\n" + ",\n".join(json.dumps(k, ensure_ascii=False) + ": " + json.dumps(v, ensure_ascii=False)
                                       for k, v in sorted(stats.items())) + "\n}\n")
        with open(cars_p, "w", encoding="utf-8") as f:
            json.dump(cars, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
