"""Europe / USA market filter, delivery estimate and customs in hryvnias."""
from app.services.markets import market_of


def test_market_rules():
    assert market_of({"brand": "Skoda", "model": "Octavia", "name": "1.6 TDI", "fuel": "diesel"}) == "eu"
    assert market_of({"brand": "Ford", "model": "F-150", "name": "3.5 EcoBoost", "fuel": "petrol"}) == "us"
    assert market_of({"brand": "Toyota", "model": "RAV4", "name": "2.5 АКП-8 (США)", "fuel": "petrol"}) == "us"
    assert market_of({"brand": "Tesla", "model": "Model 3", "name": "Long Range", "fuel": "electric"}) == "both"
    assert market_of({"brand": "Wuling", "model": "Mini EV", "name": "x", "fuel": "electric"}) == "other"
    assert market_of({"brand": "Suzuki", "model": "Alto", "name": "0.66", "fuel": "petrol", "displacement": 658}) == "other"
    # US-built models sold in Europe too: petrol versions in both markets, diesels in Europe only
    assert market_of({"brand": "Ford", "model": "Mustang", "name": "5.0 V8", "fuel": "petrol", "year_from": 2015}) == "both"
    assert market_of({"brand": "Jeep", "model": "Wrangler", "name": "2.8 CRD", "fuel": "diesel", "year_from": 2011}) == "eu"
    assert market_of({"brand": "Ford", "model": "Bronco", "name": "5.8 V8", "fuel": "petrol", "year_from": 1992}) == "us"
    # European electric cars that never went to the USA, domestic models of other markets
    assert market_of({"brand": "Volkswagen", "model": "ID.3", "name": "Pro", "fuel": "electric"}) == "eu"
    assert market_of({"brand": "Kia", "model": "EV3", "name": "81 kWh", "fuel": "electric"}) == "eu"
    assert market_of({"brand": "Toyota", "model": "Harrier", "name": "2.0", "fuel": "petrol", "year_from": 2020}) == "other"
    assert market_of({"brand": "Toyota", "model": "Crown", "name": "2.5 Hybrid", "fuel": "hybrid", "year_from": 2018}) == "other"
    assert market_of({"brand": "Toyota", "model": "Crown", "name": "2.5 Hybrid", "fuel": "hybrid", "year_from": 2023}) == "us"
    assert market_of({"brand": "Chevrolet", "model": "Onix", "name": "1.0 Turbo", "fuel": "petrol", "year_from": 2020}) == "other"


def test_cars_market_filter(client):
    every = client.get("/api/cars", params={"limit": 200}).json()
    us = client.get("/api/cars", params={"market": "us", "limit": 200}).json()
    eu = client.get("/api/cars", params={"market": "eu", "limit": 200}).json()
    assert us["count"] < every["count"] and eu["count"] < every["count"]
    assert all(c["market"] in ("us", "both") for c in us["items"])
    assert all(c["market"] in ("eu", "both") for c in eu["items"])
    r = client.post("/api/rating", json={"filters": {"market": "us"}, "limit": 20}).json()
    assert all(x["car"]["market"] in ("us", "both") for x in r["ranked"])


def test_model_page_market(client):
    d = client.get("/api/models/Skoda/Octavia", params={"market": "us"}).json()
    assert d["generations_list"] == [] and d["other_markets"] > 0
    assert client.get("/api/models", params={"market": "us", "brand": "Skoda"}).json() == []


def test_delivery_us_and_eu(client):
    us = client.post("/api/delivery", json={"origin": "us", "region": "west", "port": "klaipeda", "body": "pickup"}).json()
    east = client.post("/api/delivery", json={"origin": "us", "region": "northeast", "port": "klaipeda", "body": "sedan"}).json()
    assert us["total"]["usd"] > east["total"]["usd"] > 1500
    assert set(us["total"]) == {"usd", "eur", "uah"}
    pl = client.post("/api/delivery", json={"origin": "eu", "country": "poland"}).json()
    de = client.post("/api/delivery", json={"origin": "eu", "country": "germany"}).json()
    drive = client.post("/api/delivery", json={"origin": "eu", "country": "germany", "mode": "drive"}).json()
    assert pl["total"]["usd"] < de["total"]["usd"] and drive["lines"][0]["label"] == "Дорога до авто"
    assert client.post("/api/delivery", json={"origin": "eu", "country": "mars"}).status_code == 422
    opts = client.get("/api/delivery/options").json()
    assert {"us_regions", "ports", "eu_countries"} <= set(opts)


def test_customs_in_hryvnias(client):
    base = {"production_year": 2018, "fuel": "petrol", "cc": 2000, "delivery": 0}
    usd = client.post("/api/customs", json={**base, "price": 10000, "currency": "USD", "usd_uah": 40}).json()
    uah = client.post("/api/customs", json={**base, "price": 400000, "currency": "UAH", "usd_uah": 40}).json()
    assert usd["customs_value"]["uah"] == uah["customs_value"]["uah"] == 400000
    assert client.get("/api/meta").json()["fx"]["eur_uah"] > 0
