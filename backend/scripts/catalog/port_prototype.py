"""Переносить каталог і довідник моделей у HTML прототипу на claude.ai.

Використання:
    python3 port_prototype.py ../../app/seed/cars.json ../../app/seed/models.json IN.html OUT.html

Замінює масив `const CARS = [...]` (по рядку на модифікацію) і `const DIR_MODELS = [...]`,
решту сторінки не чіпає.
"""
import json
import sys


def car_row(c):
    yf, yt = c["year_from"], c["year_to"]
    return {
        "id": c["slug"], "brand": c["brand"], "model": c["model"], "gen": c["generation"], "mod": c["name"],
        "years": f"{yf}–{yt if yt else 'досі'}", "yearFrom": yf, "yearTo": yt, "yearRef": c["year_ref"],
        "body": c["body"], "fuel": c["fuel"], "engineCode": c["engine_code"], "disp": c["displacement"],
        "hp": c["hp"], "torque": c["torque"], "trans": c["transmission"], "transType": c["trans_type"],
        "drive": c["drive"], "acc": c["acc"], "vmax": c["vmax"], "consPass": c["cons_pass"],
        "consReal": c["cons_real"], "tank": c["tank"], "battery": c["battery"], "length": c["length"],
        "width": c["width"], "height": c["height"], "wb": c["wheelbase"], "clr": c["clearance"],
        "trunk": c["trunk"], "ncap": c["ncap"], "ncapYear": c["ncap_year"], "airbags": c["airbags"],
        "assists": c["assists"] or [], "comfort": c["comfort"], "rel": c["reliability"],
        "relConf": c["reliability_confidence"],
        "issues": [[i["part"], i["frequency"], i["cost"]] for i in c.get("issues") or []],
        "maint": c["maint_per_year"], "repair": c["repair_per_year"], "dep": c["depreciation"],
        "liq": c["liquidity"], "price": c["price"], "src": c["source"], "upd": c["updated_at"],
        "status": c["status"],
    }


def model_row(m):
    return [m["brand"], m["name"], m.get("alias") or "", m["year_from"], m["year_to"], m["body"],
            m.get("years_note") or "", m.get("wikidata") or ""]


def replace_block(lines, head, rows):
    start = lines.index(head)
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == "];")
    return lines[: start + 1] + rows + lines[end:]


def main(cars_path, models_path, src, dst):
    cars = json.load(open(cars_path, encoding="utf-8"))
    models = json.load(open(models_path, encoding="utf-8"))["models"]
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    lines = open(src, encoding="utf-8").read().split("\n")
    car_rows = [" " + dump(car_row(c)) + "," for c in cars]
    car_rows[-1] = car_rows[-1].rstrip(",")
    lines = replace_block(lines, "const CARS = [", car_rows)
    model_rows = [dump(model_row(m)) + "," for m in models]
    model_rows[-1] = model_rows[-1].rstrip(",")
    lines = replace_block(lines, "const DIR_MODELS = [", model_rows)
    open(dst, "w", encoding="utf-8").write("\n".join(lines))
    print(f"cars {len(cars)} models {len(models)}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
