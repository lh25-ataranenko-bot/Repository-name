"""Applies engine_codes_manual.txt: engine families for versions of the most common models that the rule table
cannot decide. Only empty codes are filled; codes already set (by hand or by the rules) are never changed.

    python3 engine_codes_manual.py ../../app/seed/cars.json            # report
    python3 engine_codes_manual.py ../../app/seed/cars.json --write
"""
import json
import sys
from pathlib import Path

TABLE = Path(__file__).with_name("engine_codes_manual.txt")
FUEL = {"p": "petrol", "d": "diesel", "h": "hybrid"}


def load(path=TABLE):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, code = (s.strip() for s in line.split(" = ", 1))
        brand, model, gen, fuel, cc, hp = key.split("|")
        k = (brand, model, gen, FUEL[fuel], int(cc), int(hp))
        if k in out:
            raise ValueError(f"duplicate entry: {line}")
        out[k] = code
    return out


def main():
    path = sys.argv[1]
    cars = json.load(open(path, encoding="utf-8"))
    table, used, filled = load(), set(), 0
    for c in cars:
        k = (c["brand"], c["model"], c["generation"], c["fuel"], c.get("displacement"), c.get("hp"))
        if k in table:
            used.add(k)
            if not c.get("engine_code"):
                c["engine_code"] = table[k]
                filled += 1
    print("filled", filled, "| unused entries:", [k for k in table if k not in used])
    if "--write" in sys.argv:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cars, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
