"""Переносить каталог і довідник моделей у HTML прототипу на claude.ai.

Використання:
    python3 port_prototype.py ../../app/seed/cars.json ../../app/seed/models.json IN.html OUT.html

Замінює масив модифікацій, `const DIR_MODELS = [...]` і рядок `const DIR_BRANDS = {...};`, решту сторінки не чіпає. Модифікації пишуться
компактно — рядок значень на модифікацію в порядку CAR_KEYS, а сторінка сама збирає з них об'єкти
(`const CARS = fromRows([...]);`), щоб 17+ тис. модифікацій вмістились у ліміт розміру сторінки.
Розуміє і старий вигляд `const CARS = [...]` (по об'єкту на рядок) і замінює його на компактний.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.services.markets import market_of  # noqa: E402


def car_row(c):
    yf, yt = c["year_from"], c["year_to"]
    return {
        "id": c["slug"], "brand": c["brand"], "model": c["model"], "gen": c["generation"], "mod": c["name"],
        "years": f"{yf}–{yt if yt else 'досі'}", "yearFrom": yf, "yearTo": yt, "yearRef": c["year_ref"],
        "body": c["body"], "fuel": c["fuel"], "engineCode": c["engine_code"], "disp": c["displacement"],
        "hp": c["hp"], "torque": c["torque"], "trans": c["transmission"], "transType": c["trans_type"],
        "drive": c["drive"], "acc": c["acc"], "vmax": c["vmax"], "consPass": c["cons_pass"],
        "consReal": c["cons_real"], "tank": c["tank"], "battery": c["battery"], "length": c["length"],
        "width": c["width"], "height": c["height"], "wb": c["wheelbase"], "clr": c["clearance"], "wt": c.get("weight"),
        "trunk": c["trunk"], "ncap": c["ncap"], "ncapYear": c["ncap_year"], "airbags": c["airbags"],
        "assists": c["assists"] or [], "comfort": c["comfort"], "rel": c["reliability"],
        "relConf": c["reliability_confidence"],
        "issues": [[i["part"], i["frequency"], i["cost"]] for i in c.get("issues") or []],
        "maint": c["maint_per_year"], "repair": c["repair_per_year"], "dep": c["depreciation"],
        "liq": c["liquidity"], "price": c["price"], "src": c["source"], "upd": c["updated_at"],
        "status": c["status"], "market": market_of(c),
    }


def model_row(m):
    return [m["brand"], m["name"], m.get("alias") or "", m["year_from"], m["year_to"], m["body"],
            m.get("years_note") or "", m.get("wikidata") or ""]


def replace_block(lines, heads, rows, new_head=None, new_end="];"):
    start = next(i for i, l in enumerate(lines) if l in heads)
    end = next(i for i in range(start + 1, len(lines)) if lines[i] in ("];", "]);"))
    return lines[:start] + [new_head or lines[start]] + rows + [new_end] + lines[end + 1:]


FROM_ROWS = ("const fromRows = rows => rows.map(r => { const c = Object.fromEntries(CAR_KEYS.map((k, i) => [k, r[i]])); "
             "c.years = `${c.yearFrom}–${c.yearTo || 'досі'}`; c.src = CAR_SOURCES[c.src]; return c; });")


def main(cars_path, models_path, src, dst):
    cars = json.load(open(cars_path, encoding="utf-8"))
    models = json.load(open(models_path, encoding="utf-8"))["models"]
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    lines = open(src, encoding="utf-8").read().split("\n")
    objs = [car_row(c) for c in cars]
    keys = [k for k in objs[0] if k != "years"]
    sources = sorted({o["src"] for o in objs}, key=str)
    for o in objs:
        o["src"] = sources.index(o["src"])
    car_rows = [" " + dump([o[k] for k in keys]) + "," for o in objs]
    car_rows[-1] = car_rows[-1].rstrip(",")
    lines = [l for l in lines if not l.startswith(("const CAR_KEYS = ", "const CAR_SOURCES = ", "const fromRows = "))]
    head = next(i for i, l in enumerate(lines) if l in ("const CARS = [", "const CARS = fromRows(["))
    lines[head:head] = ["const CAR_KEYS = " + dump(keys) + ";", "const CAR_SOURCES = " + dump(sources) + ";", FROM_ROWS]
    lines = replace_block(lines, ("const CARS = [", "const CARS = fromRows(["), car_rows, "const CARS = fromRows([", "]);")
    model_rows = [dump(model_row(m)) + "," for m in models]
    model_rows[-1] = model_rows[-1].rstrip(",")
    lines = replace_block(lines, ("const DIR_MODELS = [",), model_rows)
    brands = json.load(open(models_path, encoding="utf-8"))["brands"]
    i = next(i for i, l in enumerate(lines) if l.startswith("const DIR_BRANDS = {"))
    lines[i] = "const DIR_BRANDS = " + dump({b["name"]: [b["country"], b.get("alias") or ""] for b in brands}) + ";"
    open(dst, "w", encoding="utf-8").write("\n".join(lines))
    print(f"cars {len(cars)} models {len(models)}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
