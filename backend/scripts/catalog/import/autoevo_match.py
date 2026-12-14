"""Matches the pages of the autoevolution.com dataset (github.com/ilyasozkurt/automobile-models-and-specs,
automobiles.json.zip unpacked) to the catalogue's models and generations.

Usage: python autoevo_match.py DATASET_DIR cars.json models.json map.json [N]  (prints the N most common misses)
Then: python autoevo_rows.py DATASET_DIR cars.json map.json rows.txt, and feed rows.txt to add_variants.py and propagate.py."""
import json, re, sys, html, collections
DS, CARS, MODELS = sys.argv[1:4]
a = json.load(open(DS+'/automobiles.json')); E = json.load(open(DS+'/engines.json'))
B = {x['id']: x['name'] for x in json.load(open(DS+'/brands.json'))}
cars = json.load(open(CARS)); models = json.load(open(MODELS))['models']
BMAP = {'MERCEDES BENZ':'Mercedes-Benz','Mercedes-AMG':'Mercedes-Benz','DS AUTOMOBILES':'DS','RAM Trucks':'Ram','TATA MOTORS':'Tata',
        'MARUTI SUZUKI':None,'SSANGYONG':'SsangYong','VAUXHALL':None}
ours = {}
for m in models: ours.setdefault(m['brand'].lower(), []).append(m)
def brand_of(n):
    if n in BMAP: return BMAP[n]
    for b in {m['brand'] for m in models}:
        if b.lower() == n.lower(): return b
norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()
def parse(x):
    n = html.unescape(x['name']).replace('Photos, engines & full specs', '').strip()
    b = B[x['brand_id']]
    m = re.match(r'^(\d{4})\s+(.*)$', n)
    if m:
        yf = yt = int(m.group(1)); rest = m.group(2)
    else:
        m = re.search(r'\s(\d{4})-(\d{4}|Present)$', n)
        if m:
            yf = int(m.group(1)); yt = None if m.group(2) == 'Present' else int(m.group(2)); rest = n[:m.start()]
        else:
            m = re.search(r'\s(\d{4})$', n)
            if not m: return None
            yf = yt = int(m.group(1)); rest = n[:m.start()]
    r = norm(rest); bn = norm(b)
    for pref in (bn, norm(b.replace('MERCEDES BENZ','mercedes')), 'mercedes benz', 'mercedes amg'):
        if r.startswith(pref + ' '): r = r[len(pref)+1:]; break
    return b, r, yf, yt
def model_match(brand, r):
    cands = []
    for m in ours.get(brand.lower(), []):
        for nm in filter(None, [m['name'], m.get('alias'), *m['name'].split('/')]):
            for alias in {norm(nm), norm(re.sub(r'-?class$', '', nm, flags=re.I)), norm(nm.replace('Series',''))}:
                if alias and (r == alias or r.startswith(alias + ' ')):
                    cands.append((len(alias), m))
    if brand == 'Mazda':
        mm = re.match(r'(?:mazda\s*)?(\d)\b', r)
    return max(cands, key=lambda t: t[0])[1] if cands else None
RW = [('Audi', r'^(?:s|rs ?)(\d)\b', r'a\1'), ('Audi', r'^(?:sq|rs q)(\d)\b', r'q\1'), ('Audi', r'^tts\b', 'tt'), ('Audi', r'^rs e tron gt', 'e tron gt'),
 ('BMW', r'^m(\d)\b', r'\1 series'), ('BMW', r'^(\d) series', r'\1 series'), ('BMW', r'^(\d)\d\d[a-z]*\b', r'\1 series'),
 ('Mercedes-Benz', r'^ml\b', 'm class'), ('Mercedes-Benz', r'^ce\b', 'e class'), ('Mercedes-Benz', r'^gt\b', 'amg gt'), ('Mercedes-Benz', r'^amg gt', 'amg gt'),
 ('Mercedes-Benz', r'^(cla|cls|clk|cl|glk|gla|glb|glc|gle|gls|gl|sl|slk|slc|[abcegmrsv])\s?\d+\b', r'\1 class'), ('Mercedes-Benz', r'^(slk|slc)\b', 'slc'),
 ('Mercedes-Benz', r'^([abcegmrsv]|cl|gl)\s?klasse', r'\1 class'),
 ('Jaguar', r'^xjr|^xj\d', 'xj'), ('Jaguar', r'^xk[r8]', 'xk'), ('Jaguar', r'^xfr', 'xf'), ('Jaguar', r'^xer?', 'xe'),
 ('Kia', r'^cee d', 'ceed'), ('Kia', r'^pro cee d', 'proceed'), ('Kia', r'^k7', 'cadenza'), ('Kia', r'^rondo', 'carens'),
 ('Volkswagen', r'^new beetle', 'beetle'), ('Volkswagen', r'^e golf|^crossgolf', 'golf'), ('Volkswagen', r'^cross up', 'up'),
 ('Volkswagen', r'^crosspolo', 'polo'), ('Volkswagen', r'^crosstouran', 'touran'), ('Volkswagen', r'^e up', 'up'),
 ('Aston Martin', r'^v(8|12) vantage', 'vantage'), ('Aston Martin', r'^dbx\d+', 'dbx'), ('Aston Martin', r'^dbs\d+', 'dbs superleggera'),
 ('Bentley', r'^continental gtc', 'continental gt'), ('Bentley', r'^continental flying', 'continental flying spur'),
 ('Citroen', r'^grand c4 picasso', 'c4 grand picasso'), ('Renault', r'^grand espace', 'espace'), ('Renault', r'^(19|21|25)\b', r'r\1'),
 ('Infiniti', r'^g\d+', 'g'), ('Infiniti', r'^m\d+', 'm'), ('Infiniti', r'^fx\d+', 'fx'), ('Infiniti', r'^ex\d+', 'ex'),
 ('Ram', r'^(2500|3500)', '2500'), ('Ram', r'^1500', '1500'), ('Mitsubishi', r'^3000 gt', '3000gt'), ('Nissan', r'^skyline', 'skyline'),
 ('Fiat', r'^(\d+)c?\s?abarth', '500'), ('Fiat', r'^abarth (\d+)', '500'), ('Suzuki', r'^escudo grand vitara', 'grand vitara'), ('Suzuki', r'^escudo', 'vitara'),
 ('Hyundai', r'^excel', 'pony'), ('Acura', r'^acua', ''), ('Chevrolet', r'^tracker', 'trax'),
 ('Lexus', r'^([a-z]{2})\s?\d+', r'\1'), ('Lexus', r'^([a-z]{2})[ -]?f\b', r'\1'),
 ('Porsche', r'^(911|cayenne|panamera|macan|boxster|cayman|taycan)', r'\1'),
 ('Toyota', r'^supra', 'supra'), ('Toyota', r'^land cruiser (\d+) prado|^land cruiser prado', 'land cruiser prado'), ('Toyota', r'^aurion', 'camry'),
]
gens = collections.defaultdict(list)
for c in cars: gens[(c['brand'], c['model'], c['generation'])].append(c)
gyears = {k: (min(c['year_from'] for c in v), max((c['year_to'] or 2026) for c in v)) for k, v in gens.items()}
st = collections.Counter(); unm = collections.Counter(); out = {}
for x in a:
    p = parse(x)
    if not p: st['noparse'] += 1; continue
    b, r, yf, yt = p
    br = brand_of(b)
    if not br: st['nobrand'] += 1; continue
    if (yt or 2026) < 1990: st['old'] += 1; continue
    m = model_match(br, r)
    if not m:
        for bb, pat, rep in RW:
            if bb == br and re.match(pat, r):
                m = model_match(br, re.sub(pat, rep, r, count=1))
                if m: break
    if not m: st['nomodel'] += 1; unm[br + ' | ' + r] += 1; continue
    best = None
    for (gb, gm, gg), (f, t) in gyears.items():
        if gb == br and gm == m['name']:
            ov = min(t, yt or 2026) - max(f, yf)
            # most years in common; on a tie the generation that had already started when the page's years begin
            sc = (ov, f <= yf, f)
            if ov >= 0 and (best is None or sc > best[0]): best = (sc, gg)
    if not best: st['nogen'] += 1; unm['GEN ' + br + ' ' + m['name'] + f' {yf}-{yt}'] += 1; continue
    st['ok'] += 1; out[x['id']] = (br, m['name'], best[1], yf, yt, r)
print(st)
json.dump(out, open(sys.argv[4], 'w'))
for k, v in unm.most_common(int(sys.argv[5]) if len(sys.argv) > 5 else 80): print(v, k)
