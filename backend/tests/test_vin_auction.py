"""VIN decoding, matching a VIN to catalogue modifications, and the US auction calculator."""
import pytest

from app.services import auction, vin


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No network in tests: NHTSA answers only for the VINs a test registers."""
    answers: dict[str, dict] = {}
    monkeypatch.setattr(vin, "nhtsa", lambda v, timeout=6.0: answers.get(v))
    return answers


def test_decode_offline():
    d = vin.decode("1HGCM82633A004352")  # a textbook valid VIN: check digit 3
    assert d["valid"] and d["check_digit_ok"] and d["brands"] == ["Honda"] and d["model_year"] == 2003 and d["country"] == "США"
    bad = vin.decode("1HGCM82643A004352")
    assert not bad["valid"] and "Контрольний символ" in bad["errors"][0]
    assert not vin.decode("WVWZZZ1KZ6W00000")["valid"]  # 16 characters
    assert "I, O і Q" in vin.decode("WVWZZZ1KZ6W0000O1")["errors"][0]
    golf = vin.decode("WVWZZZ1KZ6W000001")  # European VIN: no check digit, platform code 1K = Golf V
    assert golf["valid"] and golf["model"] == {"brand": "Volkswagen", "model": "Golf", "generation": "Mk5"} and golf["model_year"] == 2006
    merc = vin.decode("WDD2050461R123456")
    assert merc["model"]["generation"] == "W205" and merc["model_year"] is None  # European Mercedes VINs carry no year
    assert vin.decode("5YJ3E1EA2KF317000")["model"]["model"] == "Model 3"


def test_vin_lookup_offline(client):
    d = client.get("/api/vin/WVWZZZ1KZ6W000001").json()
    assert d["decoded"]["brand"] == "Volkswagen" and d["decoded"]["model"] == "Golf"
    assert d["candidates"] and all(c["model"] == "Golf" and c["generation"] == "Mk5" for c in d["candidates"][:3])
    # only the maker is known: the user chooses the model, then the search narrows
    d = client.get("/api/vin/JTDKN3D80A0123456").json()  # model code 8: not in the tables
    assert d["decoded"]["brand"] == "Toyota" and "Corolla" in d["choose_model"] and not d["candidates"]
    d = client.get("/api/vin/JTDKN3D80A0123456", params={"model": "Prius"}).json()
    assert d["candidates"] and all(c["model"] == "Prius" for c in d["candidates"])
    assert client.get("/api/vin/ABC").json()["valid"] is False


def test_descriptor_tables():
    """Positions 4–9 by the makers' code tables: model, generation, years, engine, body."""
    q = vin.decode("SJNFAAJ10U1234567")  # European Nissan: chassis code J10 in positions 7–9, no model year
    assert q["model"] == {"brand": "Nissan", "model": "Qashqai", "generation": "J10"} and q["model_year"] is None
    assert q["descriptor"]["models"][0]["years"] == [2006, 2013]
    du = vin.decode("UU1HSDACN45123456")  # Dacia HS = Duster I, a crossover
    assert du["model"]["model"] == "Duster" and du["descriptor"]["body"] == "crossover"
    assert vin.decode("JMBXLCW5W8U123456")["model"]["model"] == "Outlander"  # Mitsubishi chassis CW
    assert vin.decode("VF3LCYHZPHS123456")["model"]["model"] == "308"
    assert vin.decode("JMZBM646601123456")["model"]["model"] == "3"  # Mazda BM = Mazda3 III
    assert vin.decode("WF0AXXGCDA8123456")["model_year"] == 2008  # Ford of Europe: year in the 11th character
    j = vin.decode("JHMGE8H59DC123456")  # Honda GE8 = Jazz with the 1.5
    assert j["model"]["model"] == "Jazz" and j["descriptor"]["engine"]["cc"] == 1500
    g = vin.decode("WVWZZZ1KZ6W000001")["descriptor"]
    assert {m["model"] for m in g["models"]} == {"Golf", "Jetta"}  # 1K is both; the platform table settles Golf
    assert vin.descriptor("XXXZZZ1KZ6W000001", [], 2006) is None
    assert vin.online_model("BMW", "328i") == "3 Series" and vin.online_model("BMW", "X5 xDrive35i") == "X5"
    assert vin.online_model("Mercedes-Benz", "C300") == "C-Class" and vin.online_model("Toyota", "Camry") == "Camry"


def test_vin_lookup_by_tables(client):
    d = client.get("/api/vin/SJNFAAJ10U1234567").json()
    assert d["source"] == "vin_tables" and d["decoded"]["model"] == "Qashqai"
    assert d["candidates"] and all("J10" in c["generation"] for c in d["candidates"][:3])
    d = client.get("/api/vin/TMAD381ABHJ123456").json()  # Hyundai D = Elantra or i30; engine A in 2017 = the 1.4 turbo
    assert set(d["model_options"]) == {"Elantra", "i30"} and d["decoded"]["displacement"] == 1353
    assert d["candidates"][0]["model"] == "i30" and "1.4" in d["candidates"][0]["name"]
    d = client.get("/api/vin/VF1BM0B0H35123456").json()  # Renault M = Megane II or Scenic II; B = hatchback, so Megane; no year
    assert d["decoded"]["model"] == "Megane" and d["candidates"][0]["model"] == "Megane"  # the hatchback letter rules out Scenic (MPV)
    assert d["candidates"][0]["generation"].startswith("II")


def test_vin_lookup_with_nhtsa(client, offline):
    offline["5YJ3E1EA2KF317000"] = {"make": "TESLA", "model": "Model 3", "year": 2019, "displacement": None, "fuel": "electric",
                                    "hp": None, "drive": "RWD", "trim": "Standard Range Plus", "body": "Sedan"}
    d = client.get("/api/vin/5YJ3E1EA2KF317000").json()
    assert d["source"] == "nhtsa" and d["decoded"]["model"] == "Model 3" and d["decoded"]["year"] == 2019
    assert d["candidates"][0]["model"] == "Model 3" and d["candidates"][0]["year_from"] <= 2019


def test_parse_nhtsa():
    r = vin.parse_nhtsa({"Make": "TOYOTA", "Model": "Camry", "ModelYear": "2018", "DisplacementL": "2.5", "FuelTypePrimary": "Gasoline",
                         "ElectrificationLevel": "Strong HEV (Hybrid Electric Vehicle)", "DriveType": "FWD/Front-Wheel Drive"})
    assert r["fuel"] == "hybrid" and r["displacement"] == 2500 and r["drive"] == "FWD" and r["year"] == 2018
    assert vin.parse_nhtsa({"Make": ""}) is None


def test_vin_parts():
    """Every section of the VIN with what it means: region, maker, check digit, year (and the one 30 years earlier), plant, serial."""
    d = vin.decode("1HGCM82633A004352")
    by = {x["pos"]: x for x in d["parts"]}
    assert by["1"]["text"] == "Північна Америка" and "Honda" in by["1–3"]["text"] and "США" in by["1–3"]["text"]
    assert by["9"]["text"] == "збігається з розрахунком" and by["10"]["text"].startswith("2003") and "1973" not in by["10"]["text"]
    assert by["12–17"]["code"] == "004352"
    golf = {x["pos"]: x for x in vin.decode("WVWZZZ1KZ6W000001")["parts"]}
    assert "Volkswagen Golf (Mk5)" in golf["4–8"]["text"]
    k = {x["pos"]: x for x in vin.decode("5YJ3E1EA2KF317000")["parts"]}
    assert "2019" in k["10"]["text"] and "1989" in k["10"]["text"]  # K is 1989 or 2019
    assert "не закодовано" in {x["pos"]: x for x in vin.decode("WDD2050461R123456")["parts"]}["10"]["text"]
    small = {x["pos"]: x for x in vin.decode("1G9AA11N8EW123456")["parts"]}  # a 9 in 3rd place: small maker, code in 12–14
    assert "Невеликий виробник" in small["1–3"]["text"] and small["12–17"]["text"].startswith("код виробника 123")


def test_nhtsa_details_in_ukrainian():
    groups = {g["group"]: {x["label"]: x["value"] for x in g["rows"]} for g in vin.details({
        "BodyClass": "Sedan/Saloon", "SteeringLocation": "Left-Hand Drive (LHD)", "CurbWeightLB": "4100", "WheelBaseShort": "113.20",
        "GVWR": "Class 1C: 4,001 - 5,000 lb (1,814 - 2,268 kg)", "AirBagLocSide": "1st Row (Driver and Passenger)", "ESC": "Standard",
        "AdaptiveCruiseControl": "Optional", "BlindSpotMon": "Not Applicable", "PlantCountry": "UNITED STATES (USA)", "PlantCity": "FREMONT",
        "TransmissionStyle": "Automatic", "DriveType": "AWD/All-Wheel Drive", "Note": "Curb Weight (lbs): 3627-4100"})}
    assert groups["Загальне"] == {"Кузов": "седан", "Кермо": "ліве", "Повна маса": "1 814–2 268 кг (клас 1C)"}
    assert groups["Розміри й маса"] == {"Споряджена маса": "1 860 кг", "Колісна база": "2 875 мм"}
    assert groups["Пасивна безпека"]["Бічні подушки"] == "1-й ряд (водій і пасажир)"
    assert groups["Асистенти водія"] == {"Адаптивний круїз": "опція"}  # "Not Applicable" is left out
    assert groups["Активна безпека"]["Система стабілізації (ESC)"] == "стандарт"
    assert vin.component_ua("AIR BAGS,SERVICE BRAKES, HYDRAULIC") == "подушки безпеки, гальма"
    assert groups["Завод"] == {"Місто": "Fremont", "Країна": "США"} and groups["Трансмісія"]["Привід"] == "повний (AWD)"
    assert "Примітка NHTSA" in groups


def test_vin_history(client, monkeypatch):
    """Recalls, complaints and star ratings for the model year; NHTSA's answers are stubbed (no network in tests)."""
    answers = {
        "/recalls/recallsByVehicle?make=Tesla&model=Model+3&modelYear=2019": {"results": [
            {"NHTSACampaignNumber": "22V037000", "ReportReceivedDate": "27/01/2022", "Component": "ELECTRICAL SYSTEM:ADAS:SOFTWARE",
             "Summary": "s", "Consequence": "c", "Remedy": "r", "overTheAirUpdate": "True", "parkIt": "False", "parkOutSide": "False"},
            {"NHTSACampaignNumber": "19V001000", "ReportReceivedDate": "05/03/2019", "Component": "AIR BAGS", "overTheAirUpdate": False}]},
        "/complaints/complaintsByVehicle?make=Tesla&model=Model+3&modelYear=2019": {"count": 3, "results": [
            {"components": "FORWARD COLLISION AVOIDANCE", "crash": True, "fire": False, "numberOfInjuries": 1},
            {"components": "FORWARD COLLISION AVOIDANCE,ELECTRICAL SYSTEM", "crash": False, "fire": False, "numberOfInjuries": 0},
            {"components": "AIR BAGS", "crash": False, "fire": True, "numberOfInjuries": 0}]},
        "/SafetyRatings/modelyear/2019/make/Tesla/model/Model%203": {"Results": [{"VehicleId": 14094}]},
        "/SafetyRatings/VehicleId/14094": {"Results": [{"VehicleDescription": "2019 Tesla Model 3 4 DR RWD", "OverallRating": "5",
                                                         "OverallFrontCrashRating": "5", "OverallSideCrashRating": "5", "RolloverRating": "5"}]},
    }
    monkeypatch.setattr(vin, "_get_json", lambda path, timeout: answers.get(path))
    h = client.get("/api/vin-history", params={"make": "Tesla", "model": "Model 3", "year": 2019}).json()
    assert h["reachable"] and [r["campaign"] for r in h["recalls"]] == ["22V037000", "19V001000"]  # newest first
    assert h["recalls"][0]["component"] == "електрика" and h["recalls"][0]["ota"] and h["recalls"][0]["date"] == "2022-01-27"
    c = h["complaints"]
    assert c["count"] == 3 and c["top"][0] == {"component": "автогальмування", "count": 2} and (c["crashes"], c["fires"], c["injuries"]) == (1, 1, 1)
    assert h["ratings"] == [{"vehicle": "2019 Tesla Model 3 4 DR RWD", "overall": 5, "front": 5, "side": 5, "rollover": 5, "rollover_risk": None}]
    monkeypatch.setattr(vin, "_get_json", lambda path, timeout: None)  # NHTSA unreachable: the report says so, nothing is made up
    h = client.get("/api/vin-history", params={"make": "Tesla", "model": "Model 3", "year": 2019}).json()
    assert not h["reachable"] and h["recalls"] is None and h["complaints"] is None and h["ratings"] == []
    assert client.get("/api/vin-history", params={"make": "T", "model": "M", "year": 2019}).status_code == 422


def test_auction_fees():
    assert auction.buyer_fee("copart", 40) == 25 and auction.buyer_fee("copart", 5200) == 775
    assert auction.buyer_fee("copart", 20000) == 1500  # 7.5 % above the table
    assert auction.virtual_fee(50) == 0 and auction.virtual_fee(9000) == 160


def test_auction_estimate(client):
    slug = client.get("/api/cars", params={"q": "Camry", "limit": 50}).json()["items"]
    slug = next(c["slug"] for c in slug if c["model"] == "Camry" and c["price"] and c["fuel"] == "petrol")
    base = {"slug": slug, "auction": "copart", "state": "TX", "damage": "front", "lot": "12345678"}
    d = client.post("/api/auction", json=base).json()
    assert d["region"] == "texas" and d["market"]["value"] > 0
    w, rec = d["winning"], d["recommended"]
    assert 0 < w["low"] < w["high"] and rec["bid"] >= 0
    if rec["bid"]:
        # at the recommended bid the car costs the market price minus the margin, give or take the rounding
        assert abs(rec["total"] - d["market"]["value"] * 0.9) < 150
        ex = d["example"]
        assert ex["total"] == pytest.approx(ex["bid"] + ex["fees"] + ex["delivery"] + ex["customs"] + ex["other"])
    assert d["links"][0]["url"].endswith("/lot/12345678")
    flood = client.post("/api/auction", json={**base, "damage": "flood"}).json()
    assert flood["winning"]["high"] < w["high"]
    high_bid = client.post("/api/auction", json={**base, "bid": 900000 / 10}).json()
    assert high_bid["verdict"]["tone"] == "bad" and high_bid["current"]["total"] > 90000
    assert client.post("/api/auction", json={**base, "lot": "12 34"}).status_code == 422


def test_match_uses_trim_and_drive():
    from app.services import vin
    cars = [
        {"slug": "a", "brand": "Lexus", "model": "RZ", "name": "450e AWD 71 кВт·год", "year_from": 2022, "year_to": None, "drive": "AWD", "fuel": "electric"},
        {"slug": "b", "brand": "Lexus", "model": "RZ", "name": "Base 65,1 кВт·год", "year_from": 2023, "year_to": None, "drive": "AWD", "fuel": "electric"},
        {"slug": "c", "brand": "Lexus", "model": "RZ", "name": "300e FWD 71,4 кВт·год", "year_from": 2023, "year_to": None, "drive": "FWD", "fuel": "electric"},
    ]
    found = vin.match(cars, brand="Lexus", model="RZ", year=2023, drive="AWD", fuel="electric", trim="450e Luxury/Premium 15 Series")
    assert [c["slug"] for _, c in found][0] == "a"
    assert found[0][0] - found[1][0] >= 6  # clear enough to be the sure match
    assert found[-1][1]["slug"] == "c"  # front drive is not this car


def test_nhtsa_extra_fields():
    from app.services import vin
    r = {"Make": "LEXUS", "Model": "RZ", "ModelYear": "2023", "FuelTypePrimary": "Electric", "DriveType": "4WD/4-Wheel Drive/4x4",
         "OtherEngineInfo": "Front Motor: 1XM 150kW, Rear Motor: 1YM 80 kW", "EVDriveUnit": "Dual Motor", "LowerBeamHeadlampLightSource": "LED",
         "CAN_AACN": "Standard", "BodyClass": "Sport Utility Vehicle [SUV]/Multipurpose Vehicle [MPV]", "Trim": "450e Luxury/Premium"}
    p = vin.parse_nhtsa(r)
    assert p["hp"] == 313 and p["drive"] == "AWD" and p["body"] == "позашляховик / кросовер"
    rows = {x["label"]: x["value"] for g in p["details"] for x in g["rows"]}
    assert rows["Електромотори"].startswith("два") and rows["Ближнє світло"].startswith("світлодіодне")
    assert rows["Автовиклик допомоги після аварії"] == "стандарт"
