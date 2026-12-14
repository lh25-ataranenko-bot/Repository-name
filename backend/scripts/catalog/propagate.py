"""Describes unverified modifications from the already described ones of the same generation.

Usage: python propagate.py ../../app/seed/cars.json

Generation-level data (Euro NCAP, airbags, assists, comfort, liquidity, body and electrics faults) is the same
for every engine of a generation, so it is copied from the described siblings; faults tied to a particular engine
or gearbox are left out of the copy, and each modification gets its own powertrain faults and reliability
adjustment. Reliability starts from the median of the siblings with their own powertrain adjustment taken out."""
import datetime
import json
import re
import statistics
import sys
from collections import defaultdict

from powertrain import powertrain, real_consumption

POWERTRAIN_PART = re.compile(r"DSG|S tronic|мехатронік|зчеплен|робот|варіатор|CVT|DPF|сажов|EGR|AdBlue|форсунк|ТНВД|паливн|"
                             r"турбін|нагнітач|маховик|АКП|коробк|гібридн|батаре|зарядн|12-В|інвертор|e-CVT|Twin Spark|"
                             r"JTS|TFSI|TSI|N47|N20|S55|S63|ланцюг ГРМ|ремінь ГРМ|витрата оливи|розхід оливи|котушк|VCM|SH-AWD|"
                             r"Haldex|quattro|розподат|роздавальн|муфт", re.I)

cars_path = sys.argv[1]
cars = json.load(open(cars_path, encoding="utf-8"))
gens = defaultdict(list)
for c in cars:
    gens[(c["brand"], c["model"], c["generation"])].append(c)

done = 0
for key, rows in gens.items():
    described = [c for c in rows if c["status"] != "unverified" and c.get("reliability") is not None]
    todo = [c for c in rows if c["status"] == "unverified"]
    if not described or not todo:
        continue
    base = described[0]
    rel = statistics.median(c["reliability"] - powertrain(c)[1] for c in described)
    seen, shared = set(), []
    for c in described:
        for i in c["issues"]:
            if i["part"] not in seen and not POWERTRAIN_PART.search(i["part"]):
                seen.add(i["part"]); shared.append(i)
    shared = shared[:2]
    for c in todo:
        extra, d = powertrain(c)
        parts = {i["part"] for i in shared}
        issues = shared + [i for i in extra if i["part"] not in parts] or [{"part": "Підвіска (регламентний знос)", "frequency": "іноді", "cost": 300}]
        c.update(ncap=base["ncap"], ncap_year=base["ncap_year"], airbags=base["airbags"], assists=list(base["assists"]),
                 comfort=base["comfort"], reliability=int(max(0, min(100, round(rel + d)))),
                 reliability_confidence=base["reliability_confidence"], liquidity=base["liquidity"], cons_real=real_consumption(c),
                 issues=issues[:5], status="partial", source="Каталог виробника, Euro NCAP, узагальнені відгуки власників (демо)",
                 updated_at=datetime.date.today().isoformat())
        done += 1

json.dump(cars, open(cars_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("described", done, "unverified left", sum(1 for c in cars if c["status"] == "unverified"))
