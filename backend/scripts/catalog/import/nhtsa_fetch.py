"""Owners' complaints and safety recalls from NHTSA (US government open data, public domain), for the catalogue's
models sold in the United States.

    python3 nhtsa_fetch.py cars.json models      # -> nhtsa_models.jsonl: models with complaints, per make and year
    python3 nhtsa_fetch.py cars.json records     # -> nhtsa_records.jsonl: complaints and recalls per matched model-year

Uses the documented public API (api.nhtsa.gov/complaints, /recalls, /products), one request every 0.3 s; resumes
where it stopped. Matching to catalogue generations is done by nhtsa_import.py.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.nhtsa.gov"
UA = {"User-Agent": "AutoWiseCatalogBot/1.0 (car catalogue data check)"}
YEARS = range(1995, 2026)
MAKE = {"Mercedes-Benz": "MERCEDES-BENZ", "Land Rover": "LAND ROVER", "Alfa Romeo": "ALFA ROMEO", "Mini": "MINI"}
US_BRANDS = {"Acura", "Alfa Romeo", "Audi", "BMW", "Buick", "Cadillac", "Chevrolet", "Chrysler", "Dodge", "Fiat", "Ford",
             "Genesis", "GMC", "Honda", "Hummer", "Hyundai", "Infiniti", "Isuzu", "Jaguar", "Jeep", "Kia", "Land Rover",
             "Lexus", "Lincoln", "Lucid", "Maserati", "Mazda", "Mercedes-Benz", "Mercury", "Mini", "Mitsubishi", "Nissan",
             "Oldsmobile", "Plymouth", "Polestar", "Pontiac", "Porsche", "Ram", "Rivian", "Saab", "Saturn", "Scion",
             "Smart", "Subaru", "Suzuki", "Tesla", "Toyota", "Volkswagen", "Volvo"}


def get(path, **params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return {"results": []}  # no data for this combination
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    return None


def done(path, key):
    return {tuple(json.loads(line)[k] for k in key) for line in open(path)} if os.path.exists(path) else set()


def models(cars):
    out = "nhtsa_models.jsonl"
    have = done(out, ("make", "year"))
    brands = sorted({c["brand"] for c in cars} & US_BRANDS)
    with open(out, "a") as f:
        for b in brands:
            make = MAKE.get(b, b.upper())
            for y in YEARS:
                if (make, y) in have:
                    continue
                r = get("/products/vehicle/models", modelYear=y, make=make, issueType="c")
                if r is None:
                    continue
                f.write(json.dumps({"make": make, "year": y, "models": [m["model"] for m in r.get("results", [])]}) + "\n")
                f.flush()
                time.sleep(0.3)


def records(cars):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from nhtsa_import import match_all  # the same matching the import uses

    out = "nhtsa_records.jsonl"
    have = done(out, ("make", "model", "year"))
    todo = sorted({(make, model, y) for make, model, y, _ in match_all(cars, "nhtsa_models.jsonl")} - have)
    print(len(todo), "model-years to fetch", flush=True)
    with open(out, "a") as f:
        for make, model, y in todo:
            c = get("/complaints/complaintsByVehicle", make=make, model=model, modelYear=y)
            time.sleep(0.3)
            r = get("/recalls/recallsByVehicle", make=make, model=model, modelYear=y)
            time.sleep(0.3)
            if c is None or r is None:
                continue
            complaints = [{"components": x.get("components", ""), "crash": x.get("crash") in (True, "True"),
                           "fire": x.get("fire") in (True, "True")} for x in c.get("results", [])]
            recalls = [{"id": x.get("NHTSACampaignNumber"), "component": x.get("Component") or "",
                        "consequence": (x.get("Consequence") or "")[:300]} for x in r.get("results", [])]
            f.write(json.dumps({"make": make, "model": model, "year": y, "complaints": complaints,
                                "recalls": recalls}) + "\n")
            f.flush()


if __name__ == "__main__":
    cars = json.load(open(sys.argv[1], encoding="utf-8"))
    {"models": models, "records": records}[sys.argv[2]](cars)
