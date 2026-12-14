"""Matches the pages of the autoevolution.com dataset (github.com/ilyasozkurt/automobile-models-and-specs,
automobiles.json.zip unpacked, or the vehicle-makes-models
SQLite converted by adapt_gor3a.py) to the catalogue's models and generations.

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
import unicodedata
fold = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
BMAP['KGM'] = 'SsangYong'
def brand_of(n):
    if n in BMAP: return BMAP[n]
    n = fold(n)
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
    r = norm(fold(rest)); bn = norm(fold(b))
    for pref in (bn, bn.split()[0], norm(b.replace('MERCEDES BENZ','mercedes')), 'mercedes benz', 'mercedes amg'):
        if r.startswith(pref + ' '): r = r[len(pref)+1:]; break
    return b, r, yf, yt, rest
def model_match(brand, r):
    cands = []
    for m in ours.get(brand.lower(), []):
        for nm in filter(None, [m['name'], m.get('alias'), *m['name'].split('/')]):
            for alias in {norm(nm), norm(re.sub(r'-?class$', '', nm, flags=re.I)), norm(nm.replace('Series',''))}:
                if alias and (r == alias or r.startswith(alias + ' ')):
                    cands.append((len(alias), m))
                elif alias:
                    t = r.split()
                    if any(''.join(t[:k]) == alias.replace(' ', '') for k in (1, 2, 3)):
                        cands.append((len(alias), m))
    if brand == 'Mazda':
        mm = re.match(r'(?:mazda\s*)?(\d)\b', r)
    return max(cands, key=lambda t: t[0])[1] if cands else None
RW = [('Ram', r'^trucks ', ''), ('Audi', r'^s?q6\b', 'q6 e tron'), ('Ferrari', r'^daytona$', 'daytona sp3'), ('Ferrari', r'^monza\b', 'monza sp'),
 ('Ford', r'^e tourneo', 'tourneo custom'), ('Jaecoo', r'^(?:jaecoo ?)?7\b', 'j7'), ('Maserati', r'^(?:mcpura|gt2 stradale)', 'mc20'),
 ('Mercedes-Benz', r'^(?:amg )?one$', 'amg one'), ('Morgan', r'^plus 4\b', 'plus four'), ('Porsche', r'^918$', '918 spyder'),
 ('Renault', r'^city k ze', 'k ze'), ('Toyota', r'^bz us', 'bz4x'), ('Zeekr', r'^7gt', '007'), ('Alpine', r'^a110s', 'a110'),
('Audi', r'^(?:s|rs ?)(\d)\b', r'a\1'), ('Audi', r'^(?:sq|rs q)(\d)\b', r'q\1'), ('Audi', r'^tts\b', 'tt'), ('Audi', r'^rs e tron gt', 'e tron gt'),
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
 ('Audi', r'^a4l\b', 'a4'), ('Audi', r'^q5l\b', 'q5'), ('Audi', r'^allroad', 'a6 allroad'), ('Audi', r'^q4 sportback e tron', 'q4 e tron'),
 ('BMW', r'^i3s', 'i3'), ('BMW', r'^l7', '7 series'), ('BMW', r'^m (coupe|roadster)', 'z3'), ('BMW', r'^x(\d)m', r'x\1'),
 ('Chevrolet', r'^matiz spark', 'spark'), ('Chevrolet', r'^nubira lacetti', 'lacetti'), ('Chevrolet', r'^silverad', 'silverado'), ('Chevrolet', r'^bolt', 'bolt ev'),
 ('Chrysler', r'^300c', '300'), ('Citroen', r'^ds 3', 'ds3'), ('DS', r'^(?:citroen )?ds ?(\d)', r'ds \1'), ('Daewoo', r'^cielo nexia', 'nexia'),
 ('Dodge', r'^srt viper', 'viper'), ('Ferrari', r'^f355', '355'), ('Ferrari', r'^f149 california', 'california'), ('Ferrari', r'^f12\S*', 'f12berlinetta'), ('Ferrari', r'^aperta', 'laferrari'),
 ('Ferrari', r'^430 scuderia|^scuderia spider', 'f430'), ('Ferrari', r'^575 m', '575m maranello'), ('Ferrari', r'^550 barchetta', '550 maranello'),
 ('Ferrari', r'^sf90', 'sf90 stradale'), ('Fiat', r'^f595', '500'), ('Ford', r'^bullitt', 'mustang'), ('Ford', r'^raptor ranger', 'ranger'),
 ('Ford', r'^grand c max', 'c max'), ('Ford', r'^s(port|treet)ka', 'ka'), ('Ford', r'^turneo custom', 'tourneo custom'),
 ('Hyundai', r'^grand i10', 'i10'), ('Hyundai', r'^grandeur azera|^azera', 'azera'), ('Hyundai', r'^i800 h 1', 'h 1'),
 ('Infiniti', r'^i30 i35|^i3\d', 'i'), ('Infiniti', r'^ipl g', 'g'), ('Infiniti', r'^q40', 'g'), ('Infiniti', r'^qx$', 'qx56'),
 ('Kia', r'^e niro', 'niro ev'), ('Kia', r'^k9 k900', 'k900'), ('Kia', r'^k9\b', 'k900'), ('Mazda', r'^6e\b', 'mazda6e'), ('Audi', r'^q4 sportback', 'q4 e tron'), ('Mazda', r'^mazda speed mx 5', 'mx 5'),
 ('McLaren', r'^5[47]0gt|^620r', '540c'), ('McLaren', r'^675lt', '650s'), ('McLaren', r'^765lt', '720s'), ('McLaren', r'^mp4 12c', '12c'), ('McLaren', r'^gts', 'gt'),
 ('Mercedes-Benz', r'^500 e w124', 'w124'), ('Mercedes-Benz', r'^ml\d+', 'm class'), ('Mercedes-Benz', r'^amg s 63|^maybach s', 's class'),
 ('Mercedes-Benz', r'^cle\d+', 'cle'), ('Mercedes-Benz', r'^gt\d+', 'amg gt'), ('Mercedes-Benz', r'^meredes benz sls|^sls', 'sls amg'),
 ('Mercedes-Benz', r'^maybach eqs 680 suv', 'eqs suv'), ('Mercedes-Benz', r'^maybach eqs', 'eqs suv'), ('Mercedes-Benz', r'^eqt', 't class'),
 ('Mini', r'^(mini )?(copper|cooper|f55|john cooper)', 'hatch'), ('Mini', r'^clubvan', 'clubman'),
 ('Mitsubishi', r'^l 200', 'l200'), ('Mitsubishi', r'^3000$', '3000gt'), ('Nissan', r'^np300', 'navara'),
 ('Peugeot', r'^508 rxh', '508'), ('Peugeot', r'^tepee (bipper|expert|partner)', r'\1'),
 ('Porsche', r'^718 (boxster|spyder)', 'boxster'), ('Porsche', r'^(718|917) cayman', 'cayman'), ('Porsche', r'^ccayenne', 'cayenne'), ('Porsche', r'^gt3', '911'),
 ('Porsche', r'^gts sport turismo', 'panamera'), ('Ram', r'^3500', '2500'), ('Lamborghini', r'^lm 002', 'lm002'), ('Lamborghini', r'^lp780', 'aventador'),
 ('Lamborghini', r'^lamborgini huracan', 'huracan'), ('Lada', r'^11[12]\b', '110'), ('MG', r'^(\d)\b', r'mg\1'), ('MG', r'^mg (\d)', r'mg\1'), ('MG', r'^f$', 'mgf'),
 ('Land Rover', r'^lr4', 'discovery'), ('Maserati', r'^gransport', 'coupe'), ('Maserati', r'^grescale', 'grecale'), ('Jaguar', r'^xjr\d+', 'xj'),
 ('Toyota', r'^gr supra|^supra', 'gr supra'),
 ('Mazda', r'^speed mx 5', 'mx 5'), ('Renault', r'^m gane', 'megane'), ('Renault', r'^grand (kangoo|modus)', r'\1'), ('Saab', r'^9 3x', '9 3'),
 ('Smart', r'^eq (fortwo|forfour)', r'\1'), ('Smart', r'^city (coupe|cabrio)|^electric drive', 'fortwo'), ('Suzuki', r'^aerio liana', 'liana'),
 ('Suzuki', r'^s cross', 'sx4 s cross'), ('Toyota', r'^estima previa', 'previa'), ('Toyota', r'^gr corolla', 'corolla'),
 ('Toyota', r'^solara', 'camry solara'), ('Toyota', r'^prado', 'land cruiser prado'), ('Volkswagen', r'^atlass', 'atlas'), ('Volkswagen', r'^vw e up', 'up'),
 ('Subaru', r'^tribeca', 'b9 tribeca'), ('Subaru', r'^g3x justy', 'justy'), ('Subaru', r'^liberty', 'legacy'), ('DS', r'^(\d)', r'ds \1'),
]
EBY = collections.defaultdict(list)
for e in json.load(open(DS + '/engines.json')): EBY[e['automobile_id']].append(e)
gens = collections.defaultdict(list)
for c in cars: gens[(c['brand'], c['model'], c['generation'])].append(c)
gyears = {k: (min(c['year_from'] for c in v), max((c['year_to'] or 2026) for c in v)) for k, v in gens.items()}
miss = []; st = collections.Counter(); unm = collections.Counter(); out = {}
for x in a:
    p = parse(x)
    if not p: st['noparse'] += 1; continue
    b, r, yf, yt, raw = p
    br = brand_of(b)
    if not br: st['nobrand'] += 1; continue
    if (yt or 2026) < 1990: st['old'] += 1; continue
    import difflib
    if br == 'Mercedes-Benz': r = re.sub(r'\bklasse\b', 'class', r)
    tries = [r]
    t = r.split()
    if len(t) > 1 and difflib.SequenceMatcher(None, t[0], norm(br).split()[0]).ratio() >= 0.7:
        tries.append(' '.join(t[1:]))
    if br == 'Mercedes-Benz' and t[:1] == ['benz']: tries.append(' '.join(t[1:]))
    m = None
    for rr in tries:
        m = model_match(br, rr)
        if not m:
            for bb, pat, rep in RW:
                if bb == br and re.match(pat, rr):
                    m = model_match(br, re.sub(pat, rep, rr, count=1))
                    if m: break
        if m: r = rr; break
    if not m: miss.append(dict(id=x['id'], brand=br, model=None, raw=raw, r=r, yf=yf, yt=yt)); st['nomodel'] += 1; unm[br + ' | ' + r] += 1; continue
    best = None
    for (gb, gm, gg), (f, t) in gyears.items():
        if gb == br and gm == m['name']:
            ov = min(t, yt or 2026) - max(f, yf)
            # most years in common; on a tie the generation that had already started when the page's years begin
            sc = (ov, f <= yf, f)
            if ov >= 0 and (best is None or sc > best[0]): best = (sc, gg)
    if best and yf >= 2022 and best[0][0] <= 1:
        # a page starting at the end of an ongoing generation: a new generation if the wheelbase changed
        f0 = gyears[(br, m['name'], best[1])][0]
        wbs = [c['wheelbase'] for c in gens[(br, m['name'], best[1])] if c['wheelbase']]
        pw = [int(v) for e in EBY.get(x['id'], []) for v in re.findall(r'\(([\d,]+) Mm\)', (e['specs'] or {}).get('Dimensions', {}).get('Wheelbase:', ''), re.I)]
        if yf > f0 + 2 and wbs and pw and abs(sorted(wbs)[len(wbs) // 2] - pw[0]) > 30:
            best = None; st['newgen'] += 1
            miss.append(dict(id=x['id'], brand=br, model=m['name'], raw=raw, r=r, yf=yf, yt=yt)); continue
    if not best:
        for (gb, gm, gg), (f, t) in gyears.items():
            if gb == br and gm == m['name']:
                gap = max(f - (yt or 2026), yf - t)
                if gap <= 1 and (best is None or gap < best[0]): best = (gap, gg)
    if not best: st['nogen'] += 1; miss.append(dict(id=x['id'], brand=br, model=m['name'], raw=raw, r=r, yf=yf, yt=yt)); continue
    if False: unm['GEN ' + br + ' ' + m['name'] + f' {yf}-{yt}'] += 1; continue
    st['ok'] += 1; out[x['id']] = (br, m['name'], best[1], yf, yt, r)
print(st)
json.dump(out, open(sys.argv[4], 'w'))
json.dump(miss, open(sys.argv[4].replace('.json', '.miss.json'), 'w'), ensure_ascii=False)
for k, v in unm.most_common(int(sys.argv[5]) if len(sys.argv) > 5 else 80): print(v, k)
