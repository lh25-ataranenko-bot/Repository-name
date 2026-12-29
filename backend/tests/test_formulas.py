"""The checks the spec asks for: formulas must move in the right direction."""

from app.services.calc import Env, Overrides, tco
from app.services.listing import decode_vin, market_value
from app.services.query_parser import parse_query
from app.services.scoring import compute_scores, passes, weighted

CAR = {
    "slug": "x", "fuel": "petrol", "price": 20000, "cons_real": 8.0, "cons_pass": 6.5, "maint_per_year": 400,
    "repair_per_year": 300, "depreciation": 0.10, "tank": 50, "acc": 9.0, "reliability": 80, "comfort": 7,
    "ncap": 5, "airbags": 6, "assists": ["AEB"], "trunk": 500, "clearance": 160, "wheelbase": 2700,
    "body": "sedan", "trans_type": "auto", "drive": "FWD", "brand": "Test",
}


def env(**kw):
    e = Env(petrol=58.0, diesel=55.0, kwh=4.3, rate=41.0, km=15000, years=5, other=250)
    for k, v in kw.items():
        setattr(e, k, v)
    return e


def test_fuel_formula():
    r = tco(CAR, env(years=1))
    # F = (D × C / 100) × Q
    assert abs(r.F - 15000 * 8.0 / 100 * 58.0 / 41.0) < 1e-6


def test_tco_identity():
    r = tco(CAR, env())
    assert abs(r.total - (r.P + r.F + r.M + r.R + r.I + r.O - r.S)) < 1e-6


def test_more_mileage_costs_more_fuel():
    assert tco(CAR, env(km=25000)).F > tco(CAR, env(km=10000)).F


def test_lower_resale_raises_tco():
    cheap_resale = tco(CAR, env(), Overrides(dep_pct=20))
    good_resale = tco(CAR, env(), Overrides(dep_pct=5))
    assert cheap_resale.S < good_resale.S
    assert cheap_resale.total > good_resale.total


def test_missing_input_gives_no_result():
    assert tco({**CAR, "maint_per_year": None}, env()) is None


def test_passport_used_only_when_real_missing():
    r = tco({**CAR, "cons_real": None}, env(years=1))
    assert abs(r.F - 15000 * 6.5 / 100 * 58.0 / 41.0) < 1e-6
    assert r.assumptions["consumption_is_real"] is False


def test_budget_is_a_filter_not_a_weight():
    lux = {**CAR, "slug": "lux", "price": 50000, "comfort": 10}
    assert passes(lux, {"max_price": 30000})
    assert not passes(CAR, {"max_price": 30000})


def test_weighted_score_and_missing_categories():
    s, used = weighted({"economy": 80, "dynamics": None, "reliability": 60}, {"economy": 1, "dynamics": 5, "reliability": 1})
    assert s == 70 and used == 2


def test_scores_in_range():
    cars = [CAR, {**CAR, "slug": "y", "acc": 6.0, "cons_real": 10.0, "price": 30000}]
    for sc in compute_scores(cars, env()).values():
        assert all(v is None or 0 <= v <= 100 for v in sc.values())


def test_vin_validation():
    assert decode_vin("WVWZZZ3CZHE00000")["errors"]  # 16 chars
    assert any("I, O" in e for e in decode_vin("WVWZZZ3CZHEO00000")["errors"])
    ok = decode_vin("WVWZZZ3CZHE000000", "Volkswagen", 2017)
    assert ok["errors"] == [] and ok["model_year"] == 2017
    assert decode_vin("WBA8E9C50GK000000", "Toyota", 2016)["errors"]  # brand mismatch


def test_market_value_mileage_direction():
    car = {"price": 20000, "depreciation": 0.1, "year_ref": 2020}
    assert market_value(car, 2020, 50000, "good", 2026)["value"] > market_value(car, 2020, 250000, "good", 2026)["value"]


def test_parse_query():
    p = parse_query("кросовер до 25 тис $ з автоматом для сім'ї", 41.6)
    assert p["filters"] == {"max_price": 25000, "trans": "automatic", "body": "crossover"}
    assert p["preset"] == "family"


def test_production_checks():
    from app.config import Settings, production_problems

    errors, _ = production_problems(Settings(env="production"))
    assert len(errors) == 4  # default secret, admin password, db password, http app url
    ok = Settings(env="production", jwt_secret="x" * 40, admin_password="a-long-admin-pass",
                  database_url="postgresql+psycopg://autowise:S3cret@db:5432/autowise", app_url="https://autowise.ua",
                  smtp_host="smtp.example.com", redis_url="redis://redis:6379/0")
    assert production_problems(ok) == ([], [])


def test_credit_adds_interest_only_while_owned():
    from app.services.calc import Credit, loan

    no = tco(CAR, env(years=5, kasko=True))  # a bank lends only with full cover, so compare like with like
    cr = tco(CAR, env(years=5), credit=Credit(down_payment_pct=30, rate_pct=18, term_months=60))
    assert cr.C > 0 and abs(cr.total - no.total - cr.C) < 1e-6
    # annuity: 14 000 at 18 % for 60 months ≈ 355.5 a month
    ln = loan(14000, Credit(30, 18, 60), 60)
    assert abs(ln["monthly_payment"] - 355.5) < 0.5 and ln["balance_at_sale"] < 1
    # selling after 2 years of a 5-year loan: less interest, the rest of the debt is repaid by the sale
    short = loan(14000, Credit(30, 18, 60), 24)
    assert short["interest_in_period"] < ln["interest_total"] and short["balance_at_sale"] > 0
    assert loan(12000, Credit(0, 0, 24), 24)["monthly_payment"] == 500  # 0 % instalment plan


def test_insurance_is_osago_plus_optional_kasko():
    from app.services.calc import osago_usd
    base = tco(CAR, env(years=1))
    full = tco(CAR, env(years=1, kasko=True))
    assert base.I == round(osago_usd(CAR, 41.0))  # the compulsory policy alone does not depend on the price
    assert full.I == round(osago_usd(CAR, 41.0) + 20000 * 0.03)
    big = {**CAR, "displacement": 3500}
    assert osago_usd(big, 41.0) > osago_usd({**CAR, "displacement": 1400}, 41.0)


def test_old_cars_lose_value_slower_and_need_more_repairs():
    new, old = tco(CAR, env(), age=0), tco(CAR, env(), age=12)
    assert new.depreciation / new.P > old.depreciation / old.P
    assert old.R > new.R
    # without an age the catalogue's flat yearly figures are used
    flat = tco(CAR, env())
    assert flat.R == 300 * 5 and abs(flat.S - 20000 * 0.9 ** 5) < 1e-6
    # a new car over five years loses about what the catalogue rate says
    assert abs(new.S - flat.S) / flat.S < 0.03


def test_mileage_drives_service_and_repairs():
    low, high = tco(CAR, env(km=10000), age=5), tco(CAR, env(km=30000), age=5)
    assert high.M > low.M and high.R > low.R


def test_typed_figures_are_taken_as_they_are():
    r = tco(CAR, env(), Overrides(repair=500, maint=300, dep_pct=8), age=12)
    assert r.R == 500 * 5 and r.M == 300 * 5 and abs(r.S - 20000 * 0.92 ** 5) < 1e-6


def test_parse_family_spellings_and_people():
    from app.services.query_parser import parse_query
    for t in ("сімя", "сімья", "семья", "для сім'ї", "сім’я з дітьми"):
        assert parse_query(t, 41.6)["preset"] == "family", t
    r = parse_query("бензин, сімя 8 чоловік", 41.6)
    assert r["filters"] == {"fuel": "petrol", "body": "minivan"} and "8 людей: мінівен" in r["tags"]
    assert "max_price" not in r["filters"]  # the 8 is people, not money
    r = parse_query("сім осіб", 41.6)
    assert r["preset"] == "family" and "body" not in r["filters"] and any("7 людей" in t for t in r["tags"])
    assert parse_query("вісім пасажирів", 41.6)["filters"]["body"] == "minivan"
    assert parse_query("седан, 8 місць", 41.6)["filters"]["body"] == "sedan"  # the body asked for wins


def test_power_and_consumption_filters():
    from app.services.scoring import passes
    car = {"brand": "X", "model": "Y", "body": "suv", "fuel": "petrol", "trans_type": "automatic", "drive": "FWD",
           "hp": 150, "cons_pass": 7.5, "cons_real": None}
    assert not passes(car, {"hp_from": 120, "hp_to": 200, "max_cons": 8})
    assert passes(car, {"hp_from": 160})
    assert passes(car, {"hp_to": 140})
    assert passes(car, {"max_cons": 7})
    assert passes({**car, "cons_pass": None}, {"max_cons": 7})


def test_displacement_filter():
    from app.services.scoring import passes
    car = {"brand": "X", "model": "Y", "body": "suv", "fuel": "petrol", "trans_type": "automatic", "drive": "FWD", "displacement": 1598}
    assert not passes(car, {"disp_from": 1.6, "disp_to": 2.0})  # 1598 cm³ is a 1.6
    assert passes(car, {"disp_from": 2.0})
    assert passes({**car, "displacement": None}, {"disp_to": 2.0})


def test_advanced_filters_and_range():
    from app.services.scoring import passes, range_km
    car = {"brand": "X", "model": "Y", "body": "suv", "fuel": "petrol", "trans_type": "automatic", "drive": "FWD",
           "tank": 60, "cons_pass": 7.5, "cons_real": 8.0, "acc": 9.5, "trunk": 500, "length": 4600, "torque": 250, "ncap": 5}
    assert range_km(car) == 750
    assert range_km({"fuel": "electric", "battery": 75, "cons_pass": 15, "cons_real": None}) == 500
    assert range_km({"fuel": "hybrid", "hybrid_type": "phev", "tank": 50, "cons_pass": 1.2, "cons_real": None}) is None
    ok = {"range_from": 700, "acc_to": 10, "trunk_from": 450, "length_to": 4700, "torque_from": 200, "ncap_from": 5}
    assert not passes(car, ok)
    for k, v in {"range_from": 800, "acc_to": 9, "trunk_from": 600, "length_to": 4500, "torque_from": 300}.items():
        assert passes(car, {k: v}), k


def test_renault_vin_layouts():
    from app.services.vin import decode
    models = lambda v: [m["model"] for m in (decode(v)["descriptor"] or {}).get("models", [])]
    assert models("VF1RJA00X61234567") == ["Clio"]  # CMF layout: project in 4–6, the older table must not add Vel Satis
    assert models("VF1AG000X64123456") == ["Zoe"]
    assert decode("VF1JZ1B0H42123456")["descriptor"]["body"] == "minivan"  # older layout: body letter in 4
