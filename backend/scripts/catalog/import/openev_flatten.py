"""Flattens open-ev-data src/<make>/<model>/<year>/*.json (merged over base.json) into one JSON list."""
import json, os, sys, glob
SRC, OUT = sys.argv[1:3]
def merge(a, b):
    r = dict(a)
    for k, v in b.items():
        r[k] = merge(r[k], v) if isinstance(v, dict) and isinstance(r.get(k), dict) else v
    return r
out = []
for base in glob.glob(os.path.join(SRC, '*', '*', 'base.json')):
    d = os.path.dirname(base); b = json.load(open(base))
    for f in glob.glob(os.path.join(d, '*', '*.json')):
        v = merge(b, json.load(open(f)))
        pt = v.get('powertrain', {}); bat = v.get('battery', {}); perf = v.get('performance', {}); dim = v.get('dimensions', {})
        eff = v.get('efficiency', {}) or {}
        rng = {r.get('cycle'): r.get('range_km') for r in (v.get('range', {}) or {}).get('rated', [])}
        out.append(dict(make=v['make']['name'], model=v['model']['name'], year=v.get('year') or int(os.path.basename(os.path.dirname(f))), trim=(v.get('trim') or {}).get('name'),
            variant=(v.get('variant') or {}).get('name'), kw=pt.get('system_power_kw'), nm=pt.get('system_torque_nm'), drive=pt.get('drivetrain'),
            kwh_net=bat.get('pack_capacity_kwh_net'), kwh_gross=bat.get('pack_capacity_kwh_gross'), acc=perf.get('acceleration_0_100_kmh_s'),
            vmax=perf.get('top_speed_kmh'), length=dim.get('length_mm'), width=dim.get('width_mm'), height=dim.get('height_mm'),
            wheelbase=dim.get('wheelbase_mm'), weight=(v.get('weights') or {}).get('curb_weight_kg'), body=(v.get('body') or {}).get('style'), wltp=rng.get('wltp'), epa=rng.get('epa'), cltc=rng.get('cltc'),
            eff=eff, markets=v.get('markets'), status=(v.get('availability') or {}).get('status'), file=os.path.relpath(f, SRC)))
json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=0)
print(len(out))
