"""The default mode without catalogue prices (Settings.show_prices = False)."""

import pytest

from app.config import get_settings
from app.services.cache import catalog_cache


@pytest.fixture
def no_prices():
    s = get_settings()
    s.show_prices = False
    catalog_cache.bump()
    yield
    s.show_prices = True
    catalog_cache.bump()


def test_meta_and_car_have_no_prices(client, no_prices):
    m = client.get("/api/meta").json()
    assert m["show_prices"] is False
    assert dict(m["categories"])["tco"] == "Витрати на утримання"
    car = client.get("/api/cars/toyota-camry-xv70").json()
    assert car["price"] is None and car["tco_5y"] is None
    assert all(v is None for v in car["price_by_year"].values())
    assert car["running_per_year"] > 0  # fuel, maintenance, repairs and other costs still count
    listed = client.get("/api/cars", params={"limit": 50}).json()["items"]
    assert all(c["price"] is None for c in listed)


def test_budget_filter_is_ignored(client, no_prices):
    r = client.post("/api/rating", json={"preset": "balanced", "filters": {"max_price": 1000}}).json()
    assert r["ranked"]  # nothing is excluded for a budget the catalogue cannot check
    assert not any("бюджет" in why or "ціну" in why for x in r["excluded"] for why in x.get("reasons", []))


def test_rating_scores_running_costs(client, no_prices):
    r = client.post("/api/rating", json={"preset": "budget"}).json()
    assert any(x["car"]["scores"]["tco"] is not None for x in r["ranked"])


def test_tco_needs_a_price_from_the_user(client, no_prices):
    body = {"slugs": ["toyota-camry-xv70"], "env": {"years": 5}}
    r = client.post("/api/tco", json=body).json()
    assert r["results"][0]["result"] is None and r["missing"] == ["toyota-camry-xv70"]
    body["overrides"] = {"toyota-camry-xv70": {"price": 18000}}
    res = client.post("/api/tco", json=body).json()["results"][0]["result"]
    assert res["P"] == 18000
    assert res["I"] == pytest.approx(res["assumptions"]["osago"] * 5, abs=5)  # compulsory policy only
    assert res["assumptions"]["age"] is not None  # counted for a used car of the catalogue's year
    body["env"]["kasko"] = True
    full = client.post("/api/tco", json=body).json()["results"][0]["result"]
    assert full["I"] - res["I"] == pytest.approx(18000 * 0.03 * 5, abs=5)  # full cover from the entered price
    assert 0 < res["depreciation"] < 18000


def test_comparison_without_price_rows(client, no_prices):
    r = client.post("/api/compare", json={"slugs": ["toyota-camry-xv70", "skoda-octavia-a7-16tdi"]}).json()
    labels = {row["label"] for g in r["table"] for row in g["rows"]}
    assert "Ціна, $" not in labels and "Володіння 5 років, $" not in labels
    assert "Утримання на рік (15 000 км), $" in labels


def test_similar_by_size_and_power(client, no_prices):
    r = client.get("/api/cars/toyota-camry-xv70/similar").json()
    assert r["items"] and r["price_band"] is None
    for c in r["items"]:
        assert c["model"] != "Camry" and c["price"] is None


def test_listing_check_without_market_value(client, no_prices):
    r = client.post("/api/check", json={"slug": "toyota-camry-xv70", "year": 2019, "km": 90000, "price": 20000}).json()
    assert r["market"] is None and r["verdict"] is None and r["checklist"]


def test_auction_with_entered_market_price(client, no_prices):
    body = {"auction": "copart", "slug": "toyota-camry-xv70", "year": 2019, "damage": "front", "run_drive": True,
            "port": "klaipeda"}
    r = client.post("/api/auction", json=body).json()
    assert r["recommended"] is None and any("ринкову ціну" in w for w in r["warnings"])
    r = client.post("/api/auction", json={**body, "market_price": 21000}).json()
    assert r["market_value"] == 21000 and r["recommended"]["bid"] > 0
