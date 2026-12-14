"""Turns matched autoevolution engines into add_variants rows, skipping ones the catalogue already has
(same fuel kind, gearbox type, drive and power within 4%) and merging the same engine from several pages.
Prices are estimated from the nearest sibling of the generation.

Usage: python autoevo_rows.py DATASET_DIR cars.json map.json rows.txt"""
import json, re, sys, collections
DS, CARS, MAP, OUT = sys.argv[1:5]
E = json.load(open(DS + '/engines.json')); mp = {int(k): v for k, v in json.load(open(MAP)).items()}
cars = json.load(open(CARS))
gens = collections.defaultdict(list)
for c in cars: gens[(c['brand'], c['model'], c['generation'])].append(c)
gy = {k: (min(c['year_from'] for c in v), None if any(c['year_to'] is None for c in v) else max(c['year_to'] for c in v)) for k, v in gens.items()}
FC = {'petrol': 'p', 'diesel': 'd', 'hybrid': 'h', 'electric': 'e', 'hydrogen': 'y'}
FUEL = {'Gasoline': 'p', 'Mild Hybrid': 'p', 'Diesel': 'd', 'Mild Hybrid Diesel': 'd', 'Hybrid': 'h', 'Hybrid Gasoline': 'h',
        'Hybrid Diesel': 'h', 'Plug-In Hybrid': 'h', 'Electric': 'e'}
DRV = {'Front Wheel Drive': 'F', 'Rear Wheel Drive': 'R', 'All Wheel Drive': 'A'}
def num(pat, s, t=float):
    m = re.search(pat, s or '', re.I)
    return t(m.group(1).replace(',', '')) if m else None
def gearbox(g, fuel):
    if fuel == 'e': return 'Редуктор', 'e'
    if not g: return None
    n = num(r'(\d+)\s*-?\s*(?:speed|automatic|manual)', g, int) or num(r'(\d+)\s*speed', g, int)
    gl = g.lower()
    if 'ecvt' in gl or 'e-cvt' in gl: return 'e-CVT', 'c'
    if 'cvt' in gl or 'multitronic' in gl or 'xtronic' in gl or 'lineartronic' in gl: return 'CVT', 'c'
    if not n or n < 3 or n > 10: return None
    for k, lab in (('s tronic', 'S tronic'), ('s-tronic', 'S tronic'), ('dsg', 'DSG'), ('pdk', 'PDK'), ('dct', 'DCT'), ('dual', 'DCT'),
                   ('edc', 'EDC'), ('smg', 'Робот'), ('sequential', 'Робот'), ('robot', 'Робот'), ('amt', 'Робот'), ('speedshift', 'SSG')):
        if k in gl: return f'{lab}-{n}', 'r'
    if 'manual' in gl: return f'МКП-{n}', 'm'
    if 'automatic' in gl or 'tronic' in gl or 'tiptronic' in gl: return f'АКП-{n}', 'a'
    return None
JUNK = re.compile(r'^(POWERSHIFT|STEPTRONIC|TIPTRONIC|AUTOMATIC|S-?TRONIC|MULTITRONIC|X-?TRONIC|SPORTSHIFT|EASYTRONIC|SELESPEED|GEARTRONIC|GASOLINE|PETROL|DIESEL|ETHANOL|DUALOGIC|SENSODRIVE|DCS|EDC|EAT\d*|MT|AT|AMT|DSG|PDK|SMG|DCT|SPEEDSHIFT|TRONIC|SPORTMATIC|ENGINE|\d+(AT|MT|AMT|DCT|CVT|DSG|SMG|PDK|AMT)|CVT|ECVT|E-CVT|FWD|RWD|AWD|4WD|4X4|2WD|[VWLIHB]\d{1,2}|I\d|W\d+|BOXER|FLAT-?\d|\(.*|HP\)|\d+HP\)?|AUTOMATIC|MANUAL|\d+-SPEED)$', re.I)
idx = collections.defaultdict(list); rows = {}; stats = collections.Counter()
for e in E:
    if e['automobile_id'] not in mp: continue
    br, mo, gen, yf, yt, _ = mp[e['automobile_id']]
    s = e['specs'] or {}
    es, ts, ps = s.get('Engine Specs', {}), s.get('Transmission Specs', {}), s.get('Performance Specs', {})
    fuel = FUEL.get(es.get('Fuel:'))
    if not fuel: stats['fuel?'] += 1; continue
    drive = DRV.get(ts.get('Drive Type:'))
    if not drive: stats['drive?'] += 1; continue
    gb = gearbox(ts.get('Gearbox:'), fuel)
    if not gb: stats['gearbox?'] += 1; continue
    tr, tt = gb
    hp = num(r'([\d,]+)\s*Hp', es.get('Total Maximum Power:') or '', int) if fuel in 'he' else None
    hp = hp or num(r'([\d,]+)\s*Hp', es.get('Power:'), int) or (num(r'([\d,]+)\s*Hp', es.get('Electrical Motor Power:'), int) if fuel == 'e' else None)
    if not hp or not 30 <= hp <= 2100: stats['hp?'] += 1; continue
    nm = num(r'([\d,]+)\s*Nm', es.get('Total Maximum Torque:') or '', int) if fuel in 'he' else None
    nm = nm or num(r'([\d,]+)\s*Nm', es.get('Torque:') or es.get('Electrical Motor Torque:'), int)
    if nm and not 50 <= nm <= 1500: nm = None
    cc = None if fuel == 'e' else num(r'([\d,]+)\s*Cm3', es.get('Displacement:'), int)
    if fuel != 'e' and (not cc or not 500 <= cc <= 9000): stats['cc?'] += 1; continue
    batt = None
    if fuel in 'eh':
        pw = s.get('Power System Specs', {})
        batt = num(r'([\d.]+)\s*kWh', pw.get('Nominal Capacity:') or pw.get('Maximum Capacity:') or pw.get('Power Pack:'))
        if batt and not 5 <= batt <= 250: batt = None
        if fuel == 'e' and not batt: stats['ev no battery'] += 1; continue
    acc = num(r'([\d.]+)\s*S\b', ps.get('Acceleration 0-62 Mph (0-100 Kph):'))
    if acc is not None and not 1.8 <= acc <= 30: acc = None
    vmax = num(r'\(([\d.]+)\s*Km/H\)', ps.get('Top Speed:'), lambda x: int(float(x)))
    if vmax is not None and not 80 <= vmax <= 450: vmax = None
    fe = s.get('Fuel Economy (Wltp)', {}).get('Combined:') or s.get('Fuel Economy (Nedc)', {}).get('Combined:')
    cons = None if fuel == 'e' else num(r'\(([\d.]+)\s*L/100Km\)', fe)
    if cons is not None:
        cons = max(cons, 1.0) if fuel == 'h' else cons
        if not 1 <= cons <= 25: cons = None
    gf, gt = gy[(br, mo, gen)]
    f, t = max(yf, gf, 1990), (gt if yt is None else (min(yt, gt) if gt else yt))
    if t is not None and t < f: f = t = max(min(yt or 9999, gt or 9999), 1990)
    if t is not None and t < 1990: stats['old'] += 1; continue
    # already in the catalogue: same fuel kind, gearbox type, drive and power within 4%
    same = [c for c in gens[(br, mo, gen)] if FC[c['fuel']] == fuel and c['trans_type'] == {'a': 'auto', 'r': 'robot', 'c': 'cvt', 'm': 'manual', 'e': 'reducer'}[tt]
            and c['drive'][0] == drive and c['hp'] and abs(c['hp'] - hp) <= max(4, hp * 0.04)]
    if same: stats['have'] += 1; continue
    sd = {x['drive'][0] for x in gens[(br, mo, gen)]}
    if drive not in sd and ((drive == 'F' and sd <= {'R', 'A'}) or (drive == 'R' and sd <= {'F', 'A'} and 'F' in sd)):
        stats['odd drive'] += 1; continue
    key = next((k for k in idx[(br, mo, gen, fuel, tt, drive)] if k[7] == tr and abs(rows[k]['hp'] - hp) <= max(4, hp * 0.04)), None)
    if key is None: key = (br, mo, gen, fuel, tt, drive, hp, tr)
    if key in rows:
        r = rows[key]; r['f'] = min(r['f'], f); r['t'] = None if (r['t'] is None or t is None) else max(r['t'], t)
        for k, v in (('acc', acc), ('vmax', vmax), ('cons', cons), ('nm', nm), ('batt', batt)):
            r[k] = r[k] or v
        stats['merged'] += 1; continue
    words = [w for w in re.sub(r'\(.*?\)', '', e['name']).split() if not JUNK.match(w)]
    disp = f'{cc / 1000:.1f}' if cc else None
    words = [w for w in words if not re.match(r'^\d\.\dL?$', w, re.I)]
    extra = ' '.join(w for w in words if (re.match(r'^[A-Za-z][A-Za-z0-9\-+]*$', w) or re.match(r'^\d{2,3}[a-zA-Z]{1,3}$', w)) and len(w) <= 12)
    while len(extra) > 30: extra = extra.rsplit(' ', 1)[0] if ' ' in extra else extra[:30]
    rows[key] = dict(br=br, mo=mo, gen=gen, fuel=fuel, cc=cc, hp=hp, nm=nm, tr=tr, tt=tt, drive=drive, acc=acc, vmax=vmax, cons=cons,
                     batt=batt, f=f, t=t, disp=disp, extra=extra)
    idx[key[:6]].append(key); stats['new'] += 1
print(stats)
# names unique inside a generation: base, then + hp, then + drive
taken = collections.defaultdict(set)
for c in cars: taken[(c['brand'], c['model'], c['generation'])].add(c['name'].lower())
def price_for(r):
    sib = [c for c in gens[(r['br'], r['mo'], r['gen'])] if c['price'] and c['hp']]
    if not sib: return None
    s = min(sib, key=lambda c: abs(c['hp'] - r['hp']) + (0 if FC[c['fuel']] == r['fuel'] else 1000))
    p = s['price'] * (r['hp'] / s['hp']) ** 0.5
    return max(500, int(round(p / 100) * 100))
out = []; noprice = 0
v = lambda x: '-' if x is None else str(x)
for r in rows.values():
    if r['fuel'] == 'e':
        base = f"Electric {r['batt']:g} кВт·год"
    else:
        base = ' '.join(x for x in [r['disp'], r['extra'] if r['extra'].lower() not in ('gasoline', 'diesel', 'turbo diesel') else '', r['tr']] if x)
        if r['fuel'] == 'h' and 'hybrid' not in base.lower(): base = base.replace(r['tr'], 'Hybrid ' + r['tr'])
    g = taken[(r['br'], r['mo'], r['gen'])]
    name = base
    for cand in (base, f"{base} {r['hp']}", f"{base} {r['hp']} {'4x4' if r['drive'] == 'A' else r['drive'] + 'WD'}"):
        if cand.lower() not in g: name = cand; break
    else: continue
    g.add(name.lower())
    price = price_for(r)
    if price is None: noprice += 1; continue
    out.append('|'.join([r['br'], r['mo'], r['gen'], name, str(r['f']), v(r['t']), str(r['f']), r['fuel'], v(r['cc']), str(r['hp']), v(r['nm']),
                         r['tr'], r['tt'], r['drive'], v(r['acc']), v(r['vmax']), v(r['cons']), v(r['batt']), str(price)]))
open(OUT, 'w').write('\n'.join(out) + '\n')
print('rows', len(out), 'noprice', noprice)
