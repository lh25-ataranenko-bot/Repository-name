"""Plain-language hints on gearboxes, engines, bodies and generation codes (services/explain.py)."""
from app.services.explain import explain_all, explain_engine, explain_generation, explain_transmission


def car(**kw):
    base = {"brand": "Toyota", "model": "Camry", "generation": "XV70", "name": "2.5 АКП-8", "body": "sedan", "fuel": "petrol",
            "engine_code": "A25A-FKS", "transmission": "АКП-8", "trans_type": "auto", "drive": "FWD", "assists": ["AEB"]}
    return {**base, **kw}


def test_gearbox_kinds_and_named_boxes():
    dsg = explain_transmission(car(transmission="DSG-7 (DQ200)", trans_type="robot"))
    assert dsg["title"].startswith("Робот з двома зчепленнями")
    assert any(f.startswith("7 — кількість передач") for f in dsg["facts"])
    assert any("DQ200" in f and "сухим" in f for f in dsg["facts"])
    assert explain_transmission(car(transmission="CVT (Jatco)", trans_type="cvt"))["title"] == "Варіатор (CVT)"
    assert explain_transmission(car(transmission="e-CVT", fuel="hybrid"))["title"] == "Гібридна коробка e-CVT"
    assert explain_transmission(car(transmission="МКП-5", trans_type="manual"))["title"].startswith("Механічна")
    assert explain_transmission(car(transmission="Редуктор", trans_type="reducer", fuel="electric"))["title"].startswith("Редуктор")


def test_engine_codes_are_decoded_only_by_known_conventions():
    toyota = explain_engine(car())
    assert toyota["title"] == "Бензиновий двигун"
    assert any("2,5 л — об’єм" in f for f in toyota["facts"])
    bmw = explain_engine(car(brand="BMW", engine_code="B47D20", fuel="diesel", name="320d"))
    assert any("D — дизель" in f and "2,0 л" in f for f in bmw["facts"])
    hyundai = explain_engine(car(brand="Hyundai", engine_code="G4KJ"))
    assert any(f.startswith("G4KJ: G — бензиновий, 4 — кількість циліндрів") for f in hyundai["facts"])
    vw = explain_engine(car(brand="Volkswagen", engine_code="CZDA (EA211)", name="1.4 TSI"))
    assert vw["title"] == "Бензиновий двигун з турбіною" and any(f.startswith("EA211") for f in vw["facts"])
    # an unknown code still says what an engine code is, without inventing a decoding
    odd = explain_engine(car(brand="Ford", engine_code="M0DA"))
    assert odd["facts"] == ["Код двигуна — заводське позначення мотора. За ним шукають запчастини, оливу й відгуки саме про цей двигун."]
    assert explain_engine(car(fuel="hybrid", hybrid_type="phev"))["title"].startswith("Плагін-гібрид")


def test_generation_codes():
    assert any(f.startswith("W213: W — седан") for f in explain_generation(car(brand="Mercedes-Benz", generation="W213"))["facts"])
    golf = explain_generation(car(brand="Volkswagen", generation="Mk7"))["facts"]
    assert golf == ["Mk7 — Mark 7, тобто сьоме покоління моделі."]
    xtrail = explain_generation(car(brand="Nissan", generation="III (T32)"))["facts"]
    assert xtrail[0].startswith("III — третє покоління") and xtrail[1].startswith("T32: T — лінія моделі")
    assert "VIN на 7-й і 8-й позиціях" in explain_generation(car(brand="Audi", generation="8Y"))["facts"][0]
    assert explain_generation(car(brand="Lada", generation="2107"))["facts"][0].startswith("2107 — заводський індекс")
    assert all(explain_all(car()).values())


def test_hints_in_the_api(client):
    c = client.get("/api/cars/toyota-camry-xv70").json()
    assert c["explain"]["transmission"]["title"] == "Класичний автомат (АКП)"
    assert c["explain"]["generation"]["label"] == "XV70"
    assert client.get("/api/cars/toyota-camry-xv70/explain").json() == c["explain"]
    rows = {r["label"]: r for g in client.post("/api/compare", json={"slugs": ["toyota-camry-xv70", "nissan-leaf-ze1-40"]}).json()["table"]
            for r in g["rows"]}
    assert rows["КПП"]["hints"][1]["title"].startswith("Редуктор")
    assert rows["Кузов"]["hints"][0]["title"] == "Седан"
    assert "hints" not in rows["Потужність, к.с."]


def test_drive_and_assists():
    from app.services.explain import explain_drive
    assert explain_drive(car(drive="FWD"))["title"] == "Передній привід"
    assert explain_drive(car(drive="AWD", brand="Audi", name="2.0 TFSI quattro"))["facts"] == ["quattro — так Audi називає свій повний привід."]
    assert "по одному на кожну вісь" in explain_drive(car(drive="AWD", fuel="electric", name="Long Range"))["facts"][0]
    e = explain_all(car(drive="RWD", assists=["AEB", "ACC", "XYZ"]))
    assert e["drive"]["title"] == "Задній привід" and list(e["assists"]) == ["AEB", "ACC"]


def test_brand_model_and_generation_hints(client):
    e = client.get("/api/cars/toyota-camry-xv70/explain").json()
    assert e["brand"]["title"] == "Toyota" and e["brand"]["text"].startswith("Країна: Японія")
    assert e["model"]["title"] == "Toyota Camry" and "седан" in e["model"]["text"]
    assert e["generation"]["title"] == "Toyota Camry XV70"
    assert any("Попереднє — XV50" in f for f in e["generation"]["facts"])
    assert all(b["hint"] and b["hint"]["facts"] for b in client.get("/api/brands").json())
    ms = client.get("/api/models", params={"brand": "Toyota"}).json()
    assert ms and all(m["hint"]["title"].startswith("Toyota ") for m in ms)
    page = client.get("/api/models/Toyota/Camry").json()
    assert page["hint"]["title"] == "Toyota Camry" and page["brand_hint"]["title"] == "Toyota"
    assert all(g["hint"]["title"].startswith("Toyota Camry ") for g in page["generations_list"])
    rows = {r["label"]: r for g in client.post("/api/compare", json={"slugs": ["toyota-camry-xv70", "nissan-leaf-ze1-40"]}).json()["table"]
            for r in g["rows"]}
    assert rows["Марка"]["hints"][1]["title"] == "Nissan" if "Марка" in rows else True
