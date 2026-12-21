"""Running costs estimated by class where the catalogue has no data."""

from app.services.estimates import apply, fit


def _car(price, maint=None, repair=None, fuel="petrol"):
    return {"price": price, "fuel": fuel, "maint_per_year": maint, "repair_per_year": repair}


def test_fit_and_apply_within_the_fitted_range():
    known = [_car(p, maint=round(30 * p ** 0.45), repair=round(40 * p ** 0.3)) for p in range(8000, 48000, 4000)]
    model = fit(known)
    cars = [_car(20000), _car(500000), _car(None), _car(20000, fuel="electric")]
    assert apply(cars, model) == 1
    assert cars[0]["estimated"] == ["maint_per_year", "repair_per_year"]
    assert abs(cars[0]["maint_per_year"] - 30 * 20000 ** 0.45) < 15
    assert cars[1]["maint_per_year"] is None  # a $500 000 car is far outside the fitted prices
    assert cars[2]["maint_per_year"] is None and cars[3]["maint_per_year"] is None  # no price; no electric data


def test_api_marks_estimates(client):
    real = client.get("/api/cars/toyota-camry-xv70").json()
    assert real["estimated"] == []
    est = client.get("/api/cars/ford-mustang-vii-s650-2-3-ecoboost-akp-10").json()
    assert est["estimated"] == ["maint_per_year", "repair_per_year"] and est["tco_5y"] is not None
    table = client.post("/api/compare", json={"slugs": ["toyota-camry-xv70", "ford-mustang-vii-s650-2-3-ecoboost-akp-10"]}).json()
    row = next(r for g in table["table"] for r in g["rows"] if r["label"].startswith("ТО на рік"))
    assert "оцінка за класом" in row["values"][1] and "оцінка" not in row["values"][0]


def test_hydrogen_borrows_the_electric_fit():
    known = [_car(p, maint=round(20 * p ** 0.45), repair=round(30 * p ** 0.3), fuel="electric") for p in range(20000, 60000, 4000)]
    cars = [_car(35000, fuel="hydrogen")]
    assert apply(cars, fit(known)) == 1 and cars[0]["maint_per_year"] is not None


def test_mirai_has_a_cost_of_ownership(client):
    car = client.get("/api/cars/toyota-mirai-jpd20-fcev").json()
    assert car["fuel"] == "hydrogen" and car["estimated"] and car["tco_5y"] is not None


def _w(slug, weight=None, gen="I", body="sedan", drive="FWD", year=2015, size=(4600, 1800, 1450)):
    return {"slug": slug, "brand": "X", "model": "Y", "generation": gen, "fuel": "petrol", "body": body, "drive": drive,
            "year_from": year, "weight": weight, "length": size[0], "width": size[1], "height": size[2]}


def test_weight_estimates_are_marked_and_never_replace_data():
    from app.services.estimates import estimate_weights
    cars = [_w(f"k{i}", 1400 + i * 5, size=(4400 + i * 10, 1800, 1450)) for i in range(40)] + [_w("gen", gen="I"), _w("other", gen="II", year=2019),
                                                           _w("size", gen="Z", body="sedan", year=1990)]
    cars[-1]["model"] = "Other"
    assert estimate_weights(cars) == 3
    assert cars[0]["weight"] == 1400 and "estimated" not in cars[0]
    gen, other, size = cars[-3:]
    assert gen["estimated"] == ["weight"] and 1450 <= gen["weight"] <= 1550 and "покоління" in gen["weight_basis"]
    assert "поколіннями моделі" in other["weight_basis"]
    assert "габаритами" in size["weight_basis"] and 1000 < size["weight"] < 2200
