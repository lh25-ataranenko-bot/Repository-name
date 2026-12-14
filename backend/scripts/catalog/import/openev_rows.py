"""open-ev-data (flattened) -> add_variants rows for models the catalogue has; prints unmatched models.
Usage: python oev_rows.py flat.json cars.json models.json rows.txt newmodels.json"""
import json, re, sys, collections
FLAT, CARS, MODELS, OUT, NEW = sys.argv[1:6]
d = json.load(open(FLAT)); cars = json.load(open(CARS)); M = json.load(open(MODELS))['models']
BR = {'škoda': 'Skoda', 'citroën': 'Citroen', 'tata motors': 'Tata', 'mg motor': 'MG', 'ds automobiles': 'DS',
      'automobili pininfarina': 'Pininfarina', 'gwm': 'Great Wall'}
MOD = {('BYD', 'Dolphin Mini'): 'Seagull', ('BYD', 'Yuan Plus'): 'Atto 3', ('BYD', 'Yuan Up'): 'Atto 2',
       ('Chery', 'Jaecoo J7'): None, ('Chery', 'Omoda E5'): None, ('Chery', 'Omoda 7'): None,
       ('Fiat', '600e'): '600', ('Ford', 'Puma Gen-E'): 'Puma', ('Genesis', 'Electrified G80'): 'G80', ('Genesis', 'GV70 Electrified'): 'GV70',
       ('Lexus', 'RZ 450e'): 'RZ', ('Lexus', 'UX 300e'): 'UX', ('Lexus', 'ES 350e'): 'ES', ('Lexus', 'ES 500e'): 'ES',
       ('Maserati', 'GranCabrio Folgore'): 'GranCabrio', ('Maserati', 'GranTurismo Folgore'): 'GranTurismo', ('Maserati', 'Grecale Folgore'): 'Grecale',
       ('Maserati', 'MC20 Folgore'): 'MC20', ('Mercedes-Benz', 'CLA EV'): 'CLA', ('Mercedes-Benz', 'G 580 EQ'): 'G-Class',
       ('Mini', 'Cooper SE'): 'Hatch', ('Mitsubishi', 'Eclipse Cross EV'): 'Eclipse Cross', ('Nissan', 'Ariya Nismo'): 'Ariya',
       ('Peugeot', 'e-3008'): '3008', ('Peugeot', 'e-5008'): '5008', ('Peugeot', 'e-408'): '408',
       ('Polestar', 'Polestar 2'): '2', ('Polestar', 'Polestar 3'): '3', ('Polestar', 'Polestar 4'): '4', ('Polestar', 'Polestar 5'): '5',
       ('Renault', '5 E-Tech'): '5', ('Renault', 'Megane E-Tech Electric'): 'Megane E-Tech', ('Renault', 'Kangoo E-Tech'): 'Kangoo',
       ('Volvo', 'EC40'): 'C40', ('Xpeng', 'P7 (2nd Generation)'): 'P7', ('Ford', 'E-Transit'): 'Transit',
       ('Nissan', 'Micra EV'): 'Micra', ('Chevrolet', 'Silverado EV'): 'Silverado', ('Chevrolet', 'Captiva EV'): 'Captiva',
       ('Tata', 'Nexon EV'): 'Nexon', ('DS', 'DS 3 E-Tense'): 'DS 3', ('DS', 'DS 4 E-Tense'): 'DS 4', ('Skoda', 'Elroq RS'): 'Elroq',
       ('Skoda', 'Enyaq Coupé iV'): 'Enyaq', ('Skoda', 'Enyaq iV'): 'Enyaq', ('MG', 'S5'): 'S5 EV', ('Ferrari', '296 GTB'): None,
       ('Ferrari', 'SF90 Spider'): None, ('Porsche', '718 Boxster'): None, ('Porsche', '718 Cayman'): None, ('BYD', 'King'): None,
       ('Great Wall', 'Haval H6 GT'): None, ('Great Wall', 'ORA 03 GT'): None, ('Great Wall', 'ORA 03 Skin'): None,
       ('Mitsubishi', 'Minicab-MiEV'): None, ('Ford', 'E-Tourneo Courier'): None, ('Ford', 'E-Transit Courier'): None, ('VinFast', 'EC Van'): None, ('Nio', 'ES6'): 'EL6', ('Nio', 'ES7'): 'EL7', ('Nio', 'ES8'): 'EL8'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
brands = {m['brand'].lower(): m['brand'] for m in M}
names = collections.defaultdict(dict)
for m in M: names[m['brand']][norm(m['name'])] = m['name']
gens = collections.defaultdict(list)
for c in cars: gens[(c['brand'], c['model'], c['generation'])].append(c)
bymodel = collections.defaultdict(list)
for k in gens: bymodel[k[:2]].append(k)
DRV = {'fwd': 'F', 'rwd': 'R', 'awd': 'A', '4wd': 'A'}
rows, unm, st = [], collections.Counter(), collections.Counter()
newm = collections.defaultdict(list)
seen = set()
for x in sorted(d, key=lambda x: (x['make'], x['model'], x['year'])):
    if re.search(r'phev|hybrid|e-?rev|extended range|\bdm-?i\b', ' '.join(filter(None, [x['model'], x['trim'] or '', x['variant'] or '', x['file']])), re.I):
        st['not bev'] += 1; continue
    b = BR.get(x['make'].lower()) or brands.get(x['make'].lower())
    if not b: st['nobrand'] += 1; continue
    mname = MOD.get((b, x['model']), '') if (b, x['model']) in MOD else names[b].get(norm(x['model'])) or names[b].get(norm(re.sub(r'(?i)\s*(electric|ev|e-tech)$', '', x['model']))) or ''
    if mname is None: st['skip'] += 1; continue
    if not mname: newm[(b, x['model'])].append(x); unm[b + ' | ' + x['model']] += 1; continue
    if not x['kw'] or not (x['kwh_net'] or x['kwh_gross']): st['nodata'] += 1; continue
    hp = round(x['kw'] * 1.3596); bat = x['kwh_net'] or x['kwh_gross']; drv = DRV.get((x['drive'] or '').lower())
    if not drv: st['nodrive'] += 1; continue
    # generation: the one whose years cover the record's year; on ties the latest start
    cand = []
    for k in bymodel[(b, mname)]:
        f = min(c['year_from'] for c in gens[k]); t = max((c['year_to'] or 2026) for c in gens[k])
        if f - 1 <= x['year'] <= t: cand.append((f, k))
    if not cand: st['nogen'] += 1; unm['GEN ' + b + ' ' + mname + ' ' + str(x['year'])] += 1; continue
    k = max(cand)[1]; sib = gens[k]
    if any(c['fuel'] == 'electric' and c['hp'] and abs(c['hp'] - hp) <= hp * 0.04 and c['drive'] == {'F': 'FWD', 'R': 'RWD', 'A': 'AWD'}[drv]
           and (not c['battery'] or abs(c['battery'] - bat) <= bat * 0.06) for c in sib):
        st['have'] += 1; continue
    key = (k, hp, drv, round(bat))
    if key in seen: st['dup'] += 1; continue
    seen.add(key)
    ev = [c for c in sib if c['fuel'] == 'electric' and c['price'] and c['hp']] or [c for c in sib if c['price'] and c['hp']]
    if not ev: st['noprice'] += 1; continue
    s = min(ev, key=lambda c: abs(c['hp'] - hp)); price = round(s['price'] * (hp / s['hp']) ** 0.45, -2)
    cons = round(bat / x['wltp'] * 100 * 1.08, 1) if x['wltp'] else '-'
    if bat < 15: st['phev'] += 1; continue
    tr = re.sub(r'\s*[\d.]+\s*kWh', '', (x['trim'] or x['variant'] or 'Electric')).strip() or 'Electric'
    bs = f"{bat:g}".replace('.', ',')
    name = f"{tr} {bs} кВт·год"
    names_g = {c['name'] for c in sib} | {r.split('|')[3] for r in rows if r.startswith(f'{b}|{mname}|{k[2]}|')}
    if name in names_g: name = f"{tr} {bs} кВт·год {hp} к.с."
    yf = x['year']; yt = '' if any(c['year_to'] is None for c in sib) else max(yf, max(c['year_to'] for c in sib))
    rows.append('|'.join(map(str, [b, mname, k[2], name, yf, yt if yt else '-', yf, 'e', '-', hp, x['nm'] or '-', 'Редуктор', 'e', drv,
                                   x['acc'] or '-', x['vmax'] or '-', cons, bat, int(price)])))
    st['new'] += 1
open(OUT, 'w').write('\n'.join(rows) + '\n')
json.dump({f'{b}|{m}': v for (b, m), v in newm.items()}, open(NEW, 'w'), ensure_ascii=False)
print(st)
for k, v in sorted(unm.items()): print(v, k)
