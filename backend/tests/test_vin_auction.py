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
    d = client.get("/api/vin/VF1BM0B0H35123456").json()  # Renault M = Megane II or Scenic II; B = hatchback, no year
    assert set(d["model_options"]) == {"Megane", "Scenic"} and d["candidates"][0]["model"] == "Megane"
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
