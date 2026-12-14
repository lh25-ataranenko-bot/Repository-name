"""Describes whole new generations: reliability, safety, comfort, liquidity, real consumption and typical faults.

Usage: python describe_generations.py ../../app/seed/cars.json rows.txt [...]

Row: brand|model|generation|ncap|ncap_year|airbags|assists|comfort|reliability|confidence|liquidity|issues
assists: space-separated AEB LKA ACC BSM RCTA or '-'; confidence and liquidity в/с/н;
issues: part:freq:cost/part:freq:cost (freq ч часто, і іноді, р рідко; no '/' inside a part name).
Applied to every unverified modification of that generation, each with its own powertrain faults."""
import datetime
import json
import sys

from powertrain import issue, powertrain, real_consumption

cars_path, *files = sys.argv[1:]
cars = json.load(open(cars_path, encoding="utf-8"))
LVL = {"в": "висока", "с": "середня", "н": "низька"}
FRQ = {"ч": "часто", "і": "іноді", "р": "рідко"}
ASSISTS = {"AEB", "LKA", "ACC", "BSM", "RCTA"}
groups = {}
for x in cars:
    if x["status"] == "unverified":
        groups.setdefault((x["brand"], x["model"], x["generation"]), []).append(x)

errors, done, seen = [], 0, set()
for f in files:
    for n, line in enumerate(open(f, encoding="utf-8"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = line.split("|")
        if len(p) != 12:
            errors.append(f"{f}:{n}: полів {len(p)}"); continue
        b, m, gen, ncap, ncap_y, bags, assists, comfort, rel, conf, liq, iss = p
        key = (b, m, gen)
        if key not in groups:
            errors.append(f"{f}:{n}: немає неописаної групи {b} {m} {gen}"); continue
        if key in seen:
            errors.append(f"{f}:{n}: повтор {b} {m} {gen}"); continue
        seen.add(key)
        num = lambda v, t=float: None if v in ("", "-") else t(v)
        try:
            base = [issue(a, FRQ[q], int(x)) for a, q, x in (i.split(":") for i in iss.split("/") if i)]
            ncap_v, ncap_yv, bags_v, comf, relv = num(ncap, int), num(ncap_y, int), num(bags, int), num(comfort), num(rel, int)
            conf_v, liq_v = LVL[conf], LVL[liq]
        except (KeyError, ValueError) as e:
            errors.append(f"{f}:{n}: {e!r}"); continue
        asl = [] if assists in ("", "-") else assists.split()
        bad = []
        if (ncap_v is None) != (ncap_yv is None): bad.append("ncap pair")
        if ncap_v is not None and not 0 <= ncap_v <= 5: bad.append("ncap")
        if not 0 <= relv <= 100 or not 0 <= comf <= 10: bad.append("score")
        if not set(asl) <= ASSISTS: bad.append("assists")
        if bags_v is not None and not 0 <= bags_v <= 14: bad.append("airbags")
        if bad:
            errors.append(f"{f}:{n} {b} {m}: {', '.join(bad)}"); continue
        for c in groups[key]:
            extra, d = powertrain(c)
            parts = {i["part"] for i in base}
            issues = base + [i for i in extra if i["part"] not in parts]
            c.update(ncap=ncap_v, ncap_year=ncap_yv, airbags=bags_v, assists=asl, comfort=comf,
                     reliability=max(0, min(100, relv + d)), reliability_confidence=conf_v, liquidity=liq_v,
                     cons_real=real_consumption(c), issues=issues[:5], status="partial",
                     source="Каталог виробника, Euro NCAP, узагальнені відгуки власників (демо)",
                     updated_at=datetime.date.today().isoformat())
            done += 1
if errors:
    print("\n".join(errors)); sys.exit(1)
json.dump(cars, open(cars_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("described", done, "generations", len(seen), "unverified left", sum(1 for x in cars if x["status"] == "unverified"))
