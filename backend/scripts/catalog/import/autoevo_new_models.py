"""Adds models and generations the catalogue lacks, from autoevolution pages the matcher could not place.
Usage: python autoevo_new_models.py DATASET_DIR cars.json models.json map.miss.json rows.txt describe.txt [autoevo_brands_table.py]
With the brands table, pages of brands the catalogue lacks are imported instead of the matcher's misses (pass [] as map.miss.json).
(map.miss.json is written by autoevo_match.py). Then add_modifications.py rows.txt, describe_generations.py describe.txt
and propagate.py. New generations without a chassis code are named by their years; their scores are the brand medians
with low confidence.
A miss entry may carry "force": [brand, model, generation, body] to place the page explicitly
(body null = an existing model; a new generation of it).
"""
import json, os, re, sys, collections, statistics, unicodedata
sys.path.insert(0, sys.argv[7]) if len(sys.argv) > 7 else None
DS, CARS, MODELS, MISS, ROWS, DESC = sys.argv[1:7]
E = collections.defaultdict(list)
for e in json.load(open(DS + '/engines.json')): E[e['automobile_id']].append(e)
cars = json.load(open(CARS)); D = json.load(open(MODELS)); miss = json.load(open(MISS))
dirm = {(m['brand'], m['name']): m for m in D['models']}
# brand, pattern on the page name (lower case) -> model, body  (body None = existing model; model None = skip)
T = """Acura|^acura csx|CSX|sedan
Acura|^acura slx|SLX|crossover
Alfa Romeo|crosswagon|Crosswagon Q4|wagon
Aston Martin|cygnet|Cygnet|hatch
Aston Martin|db ar1|DB AR1|cabrio
Aston Martin|one-77|One-77|coupe
Aston Martin|v12 zagato|V12 Zagato|coupe
Aston Martin|v8 coupe|V8|coupe
Aston Martin|valhalla|Valhalla|coupe
Aston Martin|vulcan|Vulcan|coupe
Aston Martin|v12 speedster|V12 Speedster|cabrio
Audi|coupe|Coupe|coupe
Bentley|batur|Batur|coupe
Bentley|continental [rt]\\b|Continental R|coupe
Bentley|bacalar|Bacalar|cabrio
Buick|cascada|Cascada|cabrio
Buick|rainier|Rainier|crossover
Buick|skylark|Skylark|sedan
Buick|terraza|Terraza|minivan
Cadillac|allante|Allante|cabrio
Cadillac|\\bbls\\b|BLS|sedan
Cadillac|brougham|Brougham|sedan
Cadillac|catera|Catera|sedan
Cadillac|\\belr\\b|ELR|coupe
Cadillac|\\bxts\\b|XTS|sedan
Cadillac|celestiq|Celestiq|liftback
Chevrolet|agile|Agile|hatch
Chevrolet|celta|Celta|hatch
Chevrolet|classic|Classic|sedan
Chevrolet|onix|Onix|hatch
Chevrolet|prisma|Prisma|sedan
Chevrolet|s-10|S-10|pickup
Chevrolet|\\bss\\b|SS|sedan
Chevrolet|\\bssr\\b|SSR|pickup
Chevrolet|\\bspin\\b|Spin|minivan
Chrysler|daytona|Daytona|coupe
Chrysler|new yorker|New Yorker|sedan
Chrysler|saratoga|Saratoga|sedan
Citroen|e-mehari|E-Mehari|cabrio
DS|5ls|DS 5LS|sedan
Dacia|liberta|1325 Liberta|hatch
Dacia|pick-up|Pick-up|pickup
Dacia|supernova|SuperNova|hatch
Daewoo|g2x|G2X|cabrio
Daewoo|statesman|Statesman|sedan
Daewoo|tosca|Tosca|sedan
Daewoo|winstorm|Winstorm|crossover
Daihatsu|altis|Altis|sedan
Daihatsu|ayla|Ayla|hatch
Daihatsu|trevis|Trevis|hatch
Ferrari|512 [tm]|512 TR|coupe
Ferrari|daytona sp3|Daytona SP3|cabrio
Ferrari|\\bf40\\b|F40|coupe
Ferrari|\\bf50\\b|F50|cabrio
Ferrari|f60 america|F60 America|cabrio
Ferrari|\\bsp[12]\\b|Monza SP|cabrio
Ferrari|\\bf80\\b|F80|coupe
Ferrari|\\bfxx\\b|FXX|coupe
Fiat|124 gt abarth|124 Spider|
Fiat|fiat 126|126|hatch
Fiat|argo|Argo|hatch
Fiat|mille|Mille|hatch
Fiat|viaggio|Viaggio|sedan
Fiat|600e|600|
Fiat|topolino|Topolino|hatch
Ford|econovan|Econovan|van
Ford|everest|Everest|crossover
Ford|figo|Figo|hatch
Ford|freestyle|Freestyle|crossover
Ford|super duty|Super Duty|pickup
Ford|territory|Territory|crossover
Ford|e-tourneo courier|E-Tourneo Courier|minivan
Geely|\\blc\\b|LC|hatch
Geely|mk2|MK|
Honda|airwave|Airwave|wagon
Honda|avancier|Avancier|wagon
Honda|honda beat|Beat|cabrio
Honda|mobilio|Mobilio|minivan
Honda|s660|S660|cabrio
Honda|that's|That's|hatch
Honda|prologue|Prologue|crossover
Hyundai|mistra|Mistra|sedan
Isuzu|i-series|i-Series|pickup
Isuzu|amigo|Amigo|crossover
Isuzu|hombre|Hombre|pickup
Isuzu|mu-7|MU-7|crossover
Jaguar|xj220|XJ220|coupe
Kia|ev5|EV5|crossover
Lamborghini|centenario|Centenario|coupe
Lamborghini|reventon|Reventon|coupe
Lamborghini|sian|Sian|coupe
Lamborghini|veneno|Veneno|coupe
Lancia|flavia|Flavia|cabrio
Lotus|2 eleven|2-Eleven|cabrio
Lotus|3 eleven|3-Eleven|cabrio
Lotus|europa|Europa S|coupe
Lotus|evija|Evija|coupe
MG|xpower|XPower SV|coupe
Mahindra|bolero|Bolero|crossover
Mahindra|verito|Verito|sedan
Maserati|mc 12|MC12|coupe
Mazda|biante|Biante|minivan
Mazda|cx-8|CX-8|crossover
Mazda|flairwagon|Flair Wagon|minivan
Mazda|flair|Flair|hatch
Mazda|verisa|Verisa|hatch
McLaren|speedtail|Speedtail|coupe
Mercedes-Benz|\\bclc\\b|CLC|coupe
Mercedes-Benz|stirling moss|SLR McLaren|
Mercedes-Benz|amg one|AMG One|coupe
Mercury|marauder|Marauder|sedan
Mitsubishi|attrage|Attrage|sedan
Mitsubishi|endeavor|Endeavor|crossover
Mitsubishi|raider|Raider|pickup
Nio|ep9|EP9|coupe
Nissan|crosscabriolet|Murano|
Nissan|grand livina|Grand Livina|minivan
Nissan|liberty|Liberty|minivan
Nissan|pixo|Pixo|hatch
Nissan|platina|Platina|sedan
Nissan|sakura|Sakura|hatch
Nissan|skyline gt-r|Skyline GT-R|coupe
Nissan|skyline|Skyline|sedan
Opel|senator|Senator|sedan
Peugeot|hoggar|Hoggar|pickup
Peugeot|landtrek|Landtrek|pickup
Peugeot|pick up|Pick Up|pickup
Pontiac|\\bg3\\b|G3|hatch
Pontiac|\\bg5\\b|G5|sedan
Pontiac|\\bgto\\b|GTO|coupe
Proton|arena|Arena|pickup
Proton|ertiga|Ertiga|minivan
Proton|exora|Exora|minivan
Proton|gen-2|Gen-2|hatch
Proton|inspira|Inspira|sedan
Proton|iriz|Iriz|hatch
Proton|perdana|Perdana|sedan
Proton|preve|Preve|sedan
Proton|satria|Satria Neo|hatch
Proton|savvy|Savvy|hatch
Proton|suprima|Suprima S|hatch
Proton|waja|Waja|sedan
Renault|alpine a610|Alpine A610|coupe
Renault|kiger|Kiger|crossover
Renault|kwid|Kwid|hatch
Renault|scala|Scala|sedan
Renault|sport spider|Sport Spider|cabrio
Renault|triber|Triber|minivan
Renault|renault wind|Wind|cabrio
Renault|k-ze|K-ZE|hatch
Renault|kardian|Kardian|crossover
Renault|pulse|Pulse|hatch
Rolls-Royce|flying spur|Silver Spur|
Rolls-Royce|silver dawn|Silver Dawn|sedan
Rolls-Royce|silver spirit|Silver Spirit|sedan
Saab|turbo x|9-3|
Skoda|kushaq|Kushaq|crossover
Skoda|slavia|Slavia|sedan
Smart|crossblade|Crossblade|cabrio
Subaru|exiga|Exiga|minivan
Subaru|subaru r1|R1|hatch
Subaru|subaru r2|R2|hatch
Subaru|stella|Stella|hatch
Subaru|vivio|Vivio|hatch
Suzuki|\\bapv\\b|APV|van
Suzuki|equator|Equator|pickup
Suzuki|forenza|Forenza|sedan
Suzuki|verona|Verona|sedan
Suzuki|x-90|X-90|coupe
Suzuki|ertiga|Ertiga|minivan
Suzuki|reno|Reno|hatch
Tata|altroz|Altroz|hatch
Tata|aria|Aria|crossover
Tata|indigo|Indigo|sedan
Tata|nano|Nano|hatch
Tata|sumo|Sumo|crossover
Tata|telcoline|Telcoline|pickup
Toyota|agya|Agya|hatch
Toyota|aqua|Aqua|hatch
Toyota|etios|Etios|sedan
Toyota|rukus|Rukus|wagon
Toyota|\\bvios\\b|Vios|sedan
Toyota|century suv|Century SUV|crossover
Toyota|century sedan|Century|sedan
Volkswagen|ameo|Ameo|sedan
Volkswagen|\\bgol\\b|Gol|hatch
Volkswagen|lavida|Lavida|sedan
Volkswagen|nivus|Nivus|crossover
Volkswagen|pointer|Pointer|hatch
Volkswagen|routan|Routan|minivan
Volvo|em90|EM90|minivan"""
NEWB = {}
if len(sys.argv) > 7:   # a table of brands the catalogue lacks: their pages replace the matcher's misses
    exec(open(sys.argv[7]).read())
    import html as _h
    a = json.load(open(DS + '/automobiles.json')); BN = {x['id']: x['name'] for x in json.load(open(DS + '/brands.json'))}
    miss = []
    for x in a:
        if BN[x['brand_id']] not in BRANDS: continue
        br, country = BRANDS[BN[x['brand_id']]]; NEWB[br] = country
        n = _h.unescape(x['name']).replace('Photos, engines & full specs', '').strip()
        m = re.match(r'^(\d{4})\s+(.*)$', n)
        if m: yf = yt = int(m.group(1)); rest = m.group(2)
        else:
            m = re.search(r'\s(\d{4})-(\d{4}|Present)$', n)
            if not m: continue
            yf = int(m.group(1)); yt = None if m.group(2) == 'Present' else int(m.group(2)); rest = n[:m.start()]
        miss.append(dict(id=x['id'], brand=br, model=None, raw=rest, r='', yf=yf, yt=yt))
RULES = [l.split('|') for l in T.split('\n')]
# generations missing from existing models (pages the matcher placed under the model but no generation fits)
GEN_OK = {('Alfa Romeo', 'Spider'), ('Aston Martin', 'Vantage'), ('Daewoo', 'Gentra'), ('Fiat', '500e'), ('Fiat', '600'), ('Ford', 'Bronco'),
          ('Lincoln', 'Zephyr'), ('MG', 'ZS'), ('Nissan', 'Sunny'), ('Volkswagen', 'Bora'), ('Volkswagen', 'Vento')}
REDIRECT = {('Toyota', 'Supra'): 'GR Supra', ('Ford', 'Ka'): 'Ka+'}
gens = collections.defaultdict(list)
for c in cars: gens[(c['brand'], c['model'])].append(c)
gyears = collections.defaultdict(dict)
for c in cars:
    g = gyears[(c['brand'], c['model'])].setdefault(c['generation'], [9999, 0])
    g[0] = min(g[0], c['year_from']); g[1] = max(g[1], c['year_to'] or 2026)
targets = collections.defaultdict(list)   # (brand, model) -> pages
newbody = {}
for x in miss:
    raw = x['raw'].lower()
    if x.get('force'):
        b, model, gen, body = x['force']
        targets[(b, model)].append(x)
        if body: newbody[(b, model)] = body
        continue
    if x['model']:
        mname = REDIRECT.get((x['brand'], x['model']), x['model'])
        if (x['brand'], x['model']) not in GEN_OK and mname == x['model']: continue
        if (x['yt'] or 2026) < 1990: continue
        targets[(x['brand'], mname)].append(x); continue
    for b, pat, model, body in RULES:
        if b == x['brand'] and re.search(pat, raw):
            if (x['yt'] or 2026) >= 1990:
                targets[(b, model)].append(x)
                if body: newbody[(b, model)] = body
            break
print('models', len(targets), 'new', sum(1 for k in targets if k not in dirm), 'pages', sum(map(len, targets.values())))
FUEL = {'Gasoline': 'p', 'Mild Hybrid': 'p', 'Diesel': 'd', 'Mild Hybrid Diesel': 'd', 'Hybrid': 'h', 'Hybrid Gasoline': 'h',
        'Hybrid Diesel': 'h', 'Plug-In Hybrid': 'h', 'Electric': 'e'}
DRV = {'Front Wheel Drive': 'F', 'Rear Wheel Drive': 'R', 'All Wheel Drive': 'A'}
TTN = {'a': 'auto', 'r': 'robot', 'c': 'cvt', 'm': 'manual', 'e': 'reducer'}
def num(pat, s, t=float):
    m = re.search(pat, s or '', re.I)
    return t(m.group(1).replace(',', '')) if m else None
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'autoevo_gearbox.py')).read())
def rng(v, lo, hi): return v if v is not None and lo <= v <= hi else None
# price from the nearest catalogue rows (same brand first) by year and power
pool = collections.defaultdict(list)
for c in cars:
    if c['price'] and c['hp']: pool[c['brand']].append(c)
allc = [c for c in cars if c['price'] and c['hp']]
import math
def price(brand, yr, hp, fuel):
    cand = pool[brand] if len(pool[brand]) >= 5 else allc
    near = sorted(cand, key=lambda c: abs(c['year_ref'] - yr) / 4 + abs(math.log(c['hp'] / hp)) * 3 + (0 if (c['fuel'] == 'electric') == (fuel == 'e') else 2))[:5]
    p = statistics.median(c['price'] * (hp / c['hp']) ** 0.5 for c in near)
    return min(5_000_000, max(500, int(round(p / 100) * 100)))
dep = {b: statistics.median([c['depreciation'] for c in v if c['depreciation'] is not None] or [0.1]) for b, v in pool.items()}
brel = {b: statistics.median([c['reliability'] for c in v if c['reliability'] is not None] or [70]) for b, v in pool.items()}
bcomf = {b: statistics.median([c['comfort'] for c in v if c['comfort'] is not None] or [6]) for b, v in pool.items()}
ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII']
rows, desc, newmodels = [], [], []
for (brand, model), pages in sorted(targets.items()):
    # generations: a chassis code in brackets, otherwise pages whose years overlap
    clusters = []
    for x in sorted(pages, key=lambda x: (x['yf'], x['yt'] or 9999)):
        code = re.search(r'\(([A-Z]{1,3}\d{2,3}[A-Z]?)\)', x['raw']) or (re.search(r'\b(V[TXYZEF]|W[HKML])\b', x['raw']) if brand == 'Holden' else None)
        code = code.group(1) if code else None
        for cl in clusters:
            single = x['yf'] == x['yt'] or cl['yf'] == cl['yt']
            ov = min(x['yt'] or 9999, cl['yt'] or 9999) - max(x['yf'], cl['yf'])
            if (code and cl['code'] == code) or (not code and not cl['code'] and (ov > 0 or (ov == 0 and single) or (ov == -1 and x['yf'] == x['yt'] and cl['yt'] is not None and cl['yt'] - cl['yf'] <= 1 and len({p['yf'] for p in cl['pages']}) == len(cl['pages'])))):
                cl['pages'].append(x); cl['yf'] = min(cl['yf'], x['yf']); cl['yt'] = None if (cl['yt'] is None or x['yt'] is None) else max(cl['yt'], x['yt']); break
        else:
            clusters.append(dict(code=code, pages=[x], yf=x['yf'], yt=x['yt']))
    existing = gyears.get((brand, model), {})
    for cl in clusters:
        yf, yt = max(cl['yf'], 1990), cl['yt']
        if yt is not None and yt < 1990: continue
        gname = cl['code'] or (f"{yf}–{yt}" if yt else f"{yf}–")
        forced = next((p['force'][2] for p in cl['pages'] if p.get('force')), None)
        # years shared with a generation the catalogue already has: the pages belong to it
        best = max(((min(t, yt or 2026) - max(f, yf), g) for g, (f, t) in existing.items() if min(t, yt or 2026) - max(f, yf) >= 0), default=None)
        if model in ('GR Supra', 'Ka+'): best = (0, next(iter(existing)))
        if forced: best = (0, forced) if forced in existing else None; gname = forced
        old_gen = best is not None
        if old_gen: gname = best[1]
        seen = []
        for x in cl['pages']:
            for e in E[x['id']]:
                s = e['specs'] or {}
                es, ts, ps, dm = s.get('Engine Specs', {}), s.get('Transmission Specs', {}), s.get('Performance Specs', {}), s.get('Dimensions', {})
                fuel = FUEL.get(es.get('Fuel:')); drive = DRV.get(ts.get('Drive Type:'))
                if not fuel or not drive: continue
                gb = gearbox(ts.get('Gearbox:'), fuel)
                if not gb: continue
                tr, tt = gb
                hp = (num(r'([\d,]+)\s*Hp', es.get('Total Maximum Power:') or '', int) if fuel in 'he' else None) or num(r'([\d,]+)\s*Hp', es.get('Power:'), int) \
                     or (num(r'([\d,]+)\s*Hp', es.get('Electrical Motor Power:'), int) if fuel == 'e' else None)
                if not rng(hp, 30, 2500): continue
                cc = None if fuel == 'e' else rng(num(r'([\d,]+)\s*Cm3', es.get('Displacement:'), int), 500, 9000)
                if fuel != 'e' and not cc: continue
                pw = s.get('Power System Specs', {})
                batt = rng(num(r'([\d.]+)\s*kWh', pw.get('Nominal Capacity:') or pw.get('Maximum Capacity:') or pw.get('Power Pack:')), 5, 250) if fuel in 'eh' else None
                if fuel == 'e' and not batt: continue
                if any(f == fuel and t2 == tt and d2 == drive and abs(h - hp) <= max(4, hp * .04) for f, t2, d2, h in seen): continue
                if old_gen and any(c['generation'] == gname and c['fuel'][0] == {'p': 'p', 'd': 'd', 'h': 'h', 'e': 'e'}[fuel] and c['drive'][0] == drive and c['hp'] and abs(c['hp'] - hp) <= max(4, hp * .04) and c['trans_type'] == TTN[tt] for c in gens[(brand, model)]): continue
                seen.append((fuel, tt, drive, hp))
                nm = rng(num(r'([\d,]+)\s*Nm', (es.get('Total Maximum Torque:') if fuel in 'he' else None) or es.get('Torque:') or es.get('Electrical Motor Torque:'), int), 50, 3600)
                acc = rng(num(r'([\d.]+)\s*S\b', ps.get('Acceleration 0-62 Mph (0-100 Kph):')), 1.8, 30)
                vmax = rng(num(r'\(([\d.]+)\s*Km/H\)', ps.get('Top Speed:'), lambda v: int(float(v))), 80, 500)
                fe = s.get('Fuel Economy (Wltp)', {}).get('Combined:') or s.get('Fuel Economy (Nedc)', {}).get('Combined:')
                cons = None if fuel == 'e' else num(r'\(([\d.]+)\s*L/100Km\)', fe)
                if cons is not None: cons = rng(max(cons, 1.0) if fuel == 'h' else cons, 1, 25)
                tank = None if fuel == 'e' else rng(num(r'\(([\d.]+)\s*L\)', es.get('Fuel Capacity:')), 10, 200)
                mm = lambda k, lo, hi: rng(num(r'\(([\d,]+)\s*Mm\)', dm.get(k), int), lo, hi)
                L, W, H, wb, clr = mm('Length:', 2000, 7000), mm('Width:', 1200, 2600), mm('Height:', 1000, 2500), mm('Wheelbase:', 1500, 4500), mm('Ground Clearance:', 80, 400)
                trunk = rng(num(r'\(([\d,]+)\s*L\)', dm.get('Cargo Volume:'), int), 0, 20000)
                f, t = max(x['yf'], 1990), x['yt']
                if t is not None and t < 1990: continue
                words = [w for w in re.sub(r'\(.*?\)', '', e['name']).split() if not JUNK.match(w) and not re.match(r'^\d\.\dL?$', w, re.I)]
                extra = ' '.join(w for w in words if (re.match(r'^[A-Za-z][A-Za-z0-9\-+]*$', w) or re.match(r'^\d{2,3}[a-zA-Z]{1,3}$', w)) and len(w) <= 12)
                while len(extra) > 30: extra = extra.rsplit(' ', 1)[0] if ' ' in extra else extra[:30]
                if extra.lower() in ('gasoline', 'diesel', 'turbo diesel'): extra = ''
                name = f"Electric {batt:g} кВт·год" if fuel == 'e' else ' '.join(v for v in [f'{cc / 1000:.1f}', extra, tr] if v)
                if fuel == 'h' and 'hybrid' not in name.lower(): name = name.replace(tr, 'Hybrid ' + tr)
                v = lambda z: '-' if z is None else str(z)
                rows.append(dict(key=(brand, model, gname), name=name, hp=hp, drive=drive, cols=[str(f), v(t), str(f), fuel, v(cc), str(hp), v(nm), tr, tt, drive, v(acc), v(vmax), v(cons),
                                 v(tank), v(batt), v(L), v(W), v(H), v(wb), v(clr), v(trunk), str(price(brand, f, hp, fuel)), f"{dep.get(brand, 0.1):.2f}"]))
        if not seen: continue
        if not old_gen and gname not in {d.split('|')[2] for d in desc if d.startswith(f'{brand}|{model}|')}:
            bags = 2 if yf < 1998 else 4 if yf < 2005 else 6 if yf < 2020 else 7
            ass = 'AEB LKA ACC BSM' if yf >= 2022 else 'AEB LKA' if yf >= 2020 else '-'
            desc.append(f"{brand}|{model}|{gname}|-|-|{bags}|{ass}|{bcomf.get(brand, 6):g}|{int(brel.get(brand, 70))}|н|н|")
        if (brand, model) not in dirm and (brand, model) not in {(m['brand'], m['name']) for m in newmodels}:
            newmodels.append(dict(brand=brand, name=model, alias=None, year_from=None, year_to=0, body=newbody[(brand, model)], years_note=None, wikidata=None))
        for m in [dirm.get((brand, model))] + [m for m in newmodels if (m['brand'], m['name']) == (brand, model)]:
            if m is None: continue
            m['year_from'] = yf if m['year_from'] is None else min(m['year_from'], yf)
            if m['year_to'] is not None: m['year_to'] = None if yt is None else max(m['year_to'], yt)
# unique names inside a generation
taken = collections.defaultdict(set)
for c in cars: taken[(c['brand'], c['model'], c['generation'])].add(c['name'].lower())
out = []
for r in rows:
    g = taken[r['key']]
    for cand in (r['name'], f"{r['name']} {r['hp']}", f"{r['name']} {r['hp']} {'4x4' if r['drive'] == 'A' else r['drive'] + 'WD'}"):
        if cand.lower() not in g: g.add(cand.lower()); out.append('|'.join(list(r['key']) + [cand] + r['cols'])); break
for b, country in sorted(NEWB.items()):
    if b not in {x['name'] for x in D['brands']} and any(m['brand'] == b for m in newmodels):
        D['brands'].append(dict(name=b, country=country, alias=''))
D['brands'].sort(key=lambda b: b['name'].lower())
D['models'] += newmodels
D['models'].sort(key=lambda m: (m['brand'].lower(), m['name'].lower()))
json.dump(D, open(MODELS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(ROWS, 'w').write('\n'.join(out) + '\n'); open(DESC, 'w').write('\n'.join(desc) + '\n')
print('new models', len(newmodels), 'generations', len(desc), 'rows', len(out))
