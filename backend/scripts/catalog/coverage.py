"""Prints generations with few modifications: brand|model|generation|years|count|existing names.

Usage: python coverage.py ../../app/seed/cars.json [max_count=2] [min_year_to=2024] [brand ...]"""
import collections
import json
import sys

cars = json.load(open(sys.argv[1], encoding="utf-8"))
mx = int(sys.argv[2]) if len(sys.argv) > 2 else 2
since = int(sys.argv[3]) if len(sys.argv) > 3 else 2024
brands = set(sys.argv[4:])
g = collections.defaultdict(list)
for c in cars:
    g[(c["brand"], c["model"], c["generation"])].append(c)
for (b, m, gen), v in sorted(g.items()):
    end = max((c["year_to"] or 2026) for c in v)
    if len(v) <= mx and end >= since and (not brands or b in brands):
        print(f"{b}|{m}|{gen}|{min(c['year_from'] for c in v)}-{'' if any(c['year_to'] is None for c in v) else end}|{len(v)}|"
              + "; ".join(f"{c['name']} {c['hp']}к.с." for c in v))
