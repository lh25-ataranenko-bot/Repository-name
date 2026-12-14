"""Curated new models from open-ev-data -> add_modifications rows, describe rows and models.json entries."""
import json, sys
FLAT, MODELS, ROWS, DESC = sys.argv[1:5]
d = json.load(open(FLAT))
# brand, source model, catalogue model, body, year_from, [(trim, kw, nm, kwh, drive, price)], cn
T = [
 ('Nio', 'EC7', 'EC7', 'crossover', 2023, None, 60000, 1),
 ('Nio', 'ET9', 'ET9', 'sedan', 2025, None, 110000, 1),
 ('Nio', 'Firefly EV', 'Firefly', 'hatch', 2025, None, 20000, 1),
 ('VinFast', 'VF 3', 'VF 3', 'crossover', 2024, None, 10000, 1),
 ('VinFast', 'VF 5', 'VF 5', 'crossover', 2023, None, 20000, 1),
 ('VinFast', 'VF 6', 'VF 6', 'crossover', 2024, [('Eco', 130, None, 59.6, 'F'), ('Plus', 150, None, 59.6, 'F')], 32000, 1),
 ('VinFast', 'VF 7', 'VF 7', 'crossover', 2024, [('Eco', 150, None, 75.3, 'F'), ('Plus AWD', 260, None, 75.3, 'A')], 40000, 1),
 ('VinFast', 'VF e34', 'VF e34', 'crossover', 2021, None, 28000, 1),
 ('Toyota', 'bZ3X', 'bZ3X', 'crossover', 2025, None, 16000, 0),
 ('Toyota', 'bZ5', 'bZ5', 'crossover', 2025, None, 21000, 0),
 ('Xpeng', 'G7', 'G7', 'crossover', 2025, None, 28000, 1),
 ('Voyah', 'Courage', 'Courage', 'crossover', 2023, None, 30000, 1),
 ('Dongfeng', 'eπ 007', 'eπ 007', 'sedan', 2023, None, 22000, 1),
 ('Dongfeng', 'eπ 008', 'eπ 008', 'crossover', 2024, None, 28000, 1),
 ('Leapmotor', 'B01', 'B01', 'sedan', 2025, None, 16000, 1),
 ('Leapmotor', 'Lafa 5', 'Lafa 5', 'hatch', 2025, None, 17000, 1),
 ('Chery', 'eQ7', 'eQ7', 'crossover', 2023, None, 22000, 1),
 ('Tata', 'Punch EV', 'Punch', 'crossover', 2024, None, 13000, 1),
 ('Tata', 'Tiago EV', 'Tiago', 'hatch', 2023, [('Medium Range', 45, 110, 19.2, 'F'), ('Long Range', 55, 114, 24, 'F')], 10000, 1),
 ('Tata', 'Tigor EV', 'Tigor', 'sedan', 2021, None, 13000, 1),
 ('Chevrolet', 'Spark EUV', 'Spark EUV', 'crossover', 2025, None, 16000, 0),
 ('Geely', 'EX2', 'EX2', 'hatch', 2024, None, 12000, 1),
 ('Geely', 'Panda Mini', 'Panda Mini', 'hatch', 2023, None, 6000, 1),
 ('Honda', 'e:NP2', 'e:NP2', 'crossover', 2024, None, 28000, 0),
 ('Honda', 'e:NS2', 'e:NS2', 'crossover', 2024, None, 28000, 0),
 ('Hongqi', 'E-QM5', 'E-QM5', 'sedan', 2022, None, 20000, 1),
 ('Changan', 'Deepal SL03', 'Deepal SL03', 'sedan', 2022, None, 25000, 1),
 ('Changan', 'Deepal S7', 'Deepal S7', 'crossover', 2023, None, 28000, 1),
]
BR = {'Tata Motors': 'Tata'}
rows, desc, models = [], [], []
for b, src, mname, body, yf, manual, price0, cn in T:
    recs = [x for x in d if (BR.get(x['make'], x['make']).lower(), x['model']) == (b.lower(), src)]
    if not recs: print('missing', b, src); continue
    base = next((x for x in sorted(recs, key=lambda x: -x['year']) if x['status'] == 'production' and x['kw']), recs[0])
    vs = manual or sorted({((x['trim'] or 'Electric') if x['trim'] not in (None, 'Base', 'Standard') else 'Electric', x['kw'], x['nm'],
                           x['kwh_net'] or x['kwh_gross'], {'fwd': 'F', 'rwd': 'R', 'awd': 'A'}[x['drive']])
                          for x in recs if x['kw'] and (x['kwh_net'] or x['kwh_gross']) and x['drive']}, key=lambda v: v[1])
    names = set()
    for tr, kw, nm, kwh, drv in vs:
        hp = round(kw * 1.3596)
        if hp < 30: continue
        same = [x for x in recs if x['kw'] == kw] or [base]
        acc = next((x['acc'] for x in same if x['acc']), '-'); vmax = next((x['vmax'] for x in same if x['vmax']), '-')
        rng = next((x['wltp'] or x['cltc'] or x['epa'] for x in same if (x['wltp'] or x['cltc'] or x['epa'])), None)
        k = 1.0 if any(x['wltp'] for x in same) else 1.15
        cons = round(kwh / rng * 100 * 1.08 * k, 1) if rng else '-'
        bs = f"{kwh:g}".replace('.', ',')
        name = f"{tr} {bs} кВт·год" if tr != 'Electric' else f"Electric {bs} кВт·год"
        if name in names: name += f" {hp} к.с."
        names.add(name)
        price = int(round(price0 * (hp / round(vs[0][1] * 1.3596)) ** 0.45, -2))
        r = [b, mname, 'I', name, yf, '-', max(yf, 2024), 'e', '-', hp, nm or '-', 'Редуктор', 'e', drv, acc, vmax, cons, '-', kwh,
             base['length'] or '-', base['width'] or '-', base['height'] or '-', base['wheelbase'] or '-', '-', '-', price, 0.14 if cn else 0.11]
        rows.append('|'.join(map(str, r)))
    if not names: print('no rows', b, mname); continue
    cheap = price0 < 15000
    desc.append('|'.join(map(str, [b, mname, 'I', '-', '-', 2 if cheap else 6, 'AEB' if cheap else 'AEB LKA ACC BSM', 5.5 if cheap else 7, 70, 'н', 'н', ''])))
    models.append(dict(brand=b, name=mname, alias=None, year_from=yf, year_to=None, body=body, years_note=None, wikidata=None))
open(ROWS, 'w').write('\n'.join(rows) + '\n'); open(DESC, 'w').write('\n'.join(desc) + '\n')
# models.json: insert after the brand's last model
P = MODELS; raw = json.load(open(P)); ms = raw['models']; have = {(m['brand'], m['name']) for m in ms}
for m in models:
    if (m['brand'], m['name']) in have: continue
    i = max(i for i, x in enumerate(ms) if x['brand'] == m['brand']); ms.insert(i + 1, m)
open(P, 'w').write(json.dumps(raw, ensure_ascii=False, indent=1))
print('rows', len(rows), 'models', len(models))
