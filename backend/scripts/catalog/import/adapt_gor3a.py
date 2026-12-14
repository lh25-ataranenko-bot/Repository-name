"""Writes the gor3a/vehicle-makes-models SQLite in the autoevolution layout the import scripts read
(brands.json, automobiles.json, engines.json). Usage: python adapt_gor3a.py vehicles.sqlite OUT_DIR

vehicles.sqlite comes from github.com/gor3a/vehicle-makes-models (data/vehicles.sqlite, ODbL 1.0; data from
autoevolution.com). Rows imported from it are labelled «Характеристики: vehicle-makes-models (ODbL)…» in the `source`
field, and the catalogue is published under ODbL (see app/seed/DATA_LICENSE.md)."""
import json, re, sqlite3, sys, collections
db = sqlite3.connect(sys.argv[1]); out = sys.argv[2]
q = lambda s, *a: db.execute(s, a).fetchall()
brands = [dict(id=i, name=n) for i, n in q("select id, name from makes")]
autos, engines = [], []
specs = collections.defaultdict(dict)
for eid, k, v in q("select engine_id, key, value from engine_specs"):
    if ' / ' not in k: continue
    sec, key = k.split(' / ', 1)
    sec, key = sec.title(), key.title() + ':'
    v = v.replace('L/100 km', 'L/100Km')
    if key == 'Fuel:': v = v.title()
    specs[eid].setdefault(sec, {})[key] = v
for gid, make_id, gname, ys, ye, model in q("select g.id, mo.make_id, g.name, g.year_start, g.year_end, mo.name from generations g join models mo on mo.id = g.model_id"):
    if ys is None: continue
    make = next(b['name'] for b in brands if b['id'] == make_id)
    name = re.sub(r'\s*\(\d{4}\)\s*$', '', gname).strip() or model
    for pre in (make, make.replace('-', ' '), 'AUTOMOBILES', 'Motors', make.replace('-', ' ')):
        if name.lower().startswith(pre.lower() + ' '): name = name[len(pre) + 1:].strip()
    name = re.sub(r'\band predecessors\b', '', name).strip()
    autos.append(dict(id=gid, brand_id=make_id, name=f"{make.upper()} {name} {ys}-{ye or 'Present'} Photos, engines &amp; full specs"))
for eid, gid, label in q("select id, generation_id, label from engines"):
    engines.append(dict(id=eid, automobile_id=gid, name=label, specs=specs.get(eid, {})))
for n, d in (('brands', brands), ('automobiles', autos), ('engines', engines)):
    json.dump(d, open(f'{out}/{n}.json', 'w'), ensure_ascii=False)
print(len(brands), len(autos), len(engines))
