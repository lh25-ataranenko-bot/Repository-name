"""Public API: catalogue, comparison, TCO, rating, smart search, listing check."""

import math
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..schemas import AssistantIn, AuctionIn, CheckIn, CompareIn, CustomsIn, DeliveryIn, ScenariosIn, ParseIn, RatingIn, TcoIn
from ..services import assistant, auction, customs, delivery, fuel, fx, listing, vin
from ..services.calc import Credit, Env, default_inputs, price_for_year, tco
from ..services.cache import Counter, catalog_cache
from ..services.markets import in_market
from ..services.catalog import ASSIST, BODY, DRIVE, FUEL, STATUS, TRANS, blend_owner_reliability, brand_logos, comparison_table, load_cars, unit, with_scores
from ..models import Brand, CarModel
from ..services.explain import build_context, explain_all_ctx, explain_brand, explain_model
from ..services.names import NameIndex
from ..services.query_parser import parse_query
from ..services.scoring import CATEGORIES, PRESETS, categories, explain, passes, weighted
from ..years import MIN_YEAR, max_year, span, this_year

router = APIRouter(prefix="/api", tags=["public"])

def env_key(env: Env) -> tuple:
    # Scores depend on energy prices and the exchange rate, not on mileage or period.
    return (env.petrol, env.diesel, env.kwh, env.h2, env.rate, env.other)


def scored(db: Session, env: Env | None = None) -> list[dict[str, Any]]:
    """The whole catalogue with scores, from the cache. Treat the returned dicts as read-only."""
    env = env or Env.default()
    return catalog_cache.get(("scored", *env_key(env)), lambda: with_scores(blend_owner_reliability(db, load_cars(db)), env))


def hint_ctx(db: Session) -> dict[str, Any]:
    """Catalogue groups for the brand, model and generation hints (services/explain.py); hints are memoised inside."""
    return catalog_cache.get(("hints",), lambda: build_context(scored(db)))


def index(db: Session, env: Env | None = None) -> dict[str, dict[str, Any]]:
    env = env or Env.default()
    return catalog_cache.get(("index", *env_key(env)), lambda: {c["slug"]: c for c in scored(db, env)})


def pick(db: Session, slugs: list[str], env: Env | None = None) -> list[dict[str, Any]]:
    by = index(db, env)
    missing = [s for s in slugs if s not in by]
    if missing:
        raise HTTPException(404, f"Модифікацію не знайдено: {', '.join(missing)}")
    return [by[s] for s in dict.fromkeys(slugs)]


@router.get("/fx")
def fx_rates() -> dict[str, Any]:
    """Official NBU rates of the dollar and the euro (UAH for one unit); pages poll this to follow rate changes."""
    return fx.rates()


@router.get("/fuel")
def fuel_prices() -> dict[str, Any]:
    """Average fuel prices in Ukraine (UAH per litre) used in the cost figures, with their date and source."""
    return {**fuel.prices(), "electricity": fuel.electricity()}


@router.get("/meta")
def meta() -> dict[str, Any]:
    env = Env.default()
    return {
        "fuel": FUEL, "body": BODY, "drive": DRIVE, "trans": TRANS, "assists": ASSIST, "status": STATUS,
        "categories": categories(), "presets": PRESETS,
        # False: catalogue prices are hidden, budget filters are off and the cost calculator needs a price from the user.
        "show_prices": get_settings().show_prices,
        "env": {**env.__dict__}, "current_year": this_year(), "year_min": MIN_YEAR, "year_max": max_year(),
        "fx": fx.rates(), "fuel": {**fuel.prices(), "electricity": fuel.electricity()},
    }


def build_tree(cars: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: dict[str, dict[str, dict[str, list[dict[str, str]]]]] = {}
    for c in cars:
        out.setdefault(c["brand"], {}).setdefault(c["model"], {}).setdefault(c["generation"], []).append(
            {"slug": c["slug"], "name": c["name"]})
    return [
        {"brand": b, "models": [
            {"model": m, "generations": [{"generation": g, "modifications": mods} for g, mods in sorted(gens.items())]}
            for m, gens in sorted(models.items(), key=lambda kv: kv[0].casefold())]}
        for b, models in sorted(out.items(), key=lambda kv: kv[0].casefold())
    ]


@router.get("/catalog/tree")
def tree(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Brand → model → generation → modification hierarchy."""
    return catalog_cache.get(("tree",), lambda: build_tree(scored(db)))


SORTS = {
    "reliability": lambda c: -(c["reliability"] if c["reliability"] is not None else -1),
    "price": lambda c: c["price"] if c["price"] is not None else 1e12,
    "hp": lambda c: -(c["hp"] or 0),
    "acc": lambda c: c["acc"] if c["acc"] is not None else 99,
    "cost": lambda c: c["cost_per_100km"] if c["cost_per_100km"] is not None else 1e9,
    # without prices (Settings.show_prices) the 5-year cost is unknown: the yearly running costs order the list instead
    "tco": lambda c: (c["tco_5y"] if c["tco_5y"] is not None else c.get("running_per_year") or 1e12)
    if c["tco_5y"] is not None or c["price"] is None else 1e12,
    # still made first, then by the last and the first production year
    "newest": lambda c: (-(c.get("year_to") or 9999), -(c.get("year_from") or 0)),
}
SORTS["recommended"] = SORTS["reliability"]


def group_by_generation(cars: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One card per brand + model + generation: the first in the current order, with how many versions it stands for."""
    out: list[dict[str, Any]] = []
    at: dict[tuple[str, str, str], dict[str, Any]] = {}
    for c in cars:
        k = (c["brand"], c["model"], c["generation"])
        g = at.get(k)
        if g is None:
            at[k] = g = {**c, "group_count": 1, "group_others": [], "group_more": []}
            out.append(g)
        else:
            g["group_count"] += 1
            if len(g["group_others"]) < 4:
                g["group_others"].append(c["name"])
                # the same versions with their links, so a card can open one of them directly
                g["group_more"].append({"slug": c["slug"], "name": c["name"]})
    return out


def diversify(cars: list[dict[str, Any]], penalty: float = 6.0) -> list[dict[str, Any]]:
    """"Recommended" order: by reliability, but each further card of the same brand loses `penalty` points, so the
    first screens show many makes instead of a long run of the most reliable one. Cars without a score stay last."""
    seen: dict[str, int] = {}
    seen_model: dict[tuple[str, str], int] = {}
    keyed = []
    for i, c in enumerate(cars):
        n, m = seen.get(c["brand"], 0), seen_model.get((c["brand"], c["model"]), 0)
        seen[c["brand"]], seen_model[(c["brand"], c["model"])] = n + 1, m + 1
        r = c.get("reliability")  # another generation of the same model loses a little more
        keyed.append(((0, -(r - penalty * n - 2 * penalty * m)) if r is not None else (1, 0), i, c))
    keyed.sort(key=lambda t: (t[0], t[1]))
    return [c for _, _, c in keyed]


@router.get("/cars")
def list_cars(
    db: Session = Depends(get_db),
    q: str | None = Query(None, max_length=100),
    brand: str | None = None,
    body: str | None = None,
    fuel: str | None = None,
    trans: Literal["any", "automatic", "manual"] | None = None,
    drive: str | None = None,
    max_price: float | None = Query(None, ge=0),
    model: str | None = Query(None, max_length=80),
    year: int | None = Query(None, ge=MIN_YEAR, le=2100),
    year_from: int | None = Query(None, ge=MIN_YEAR, le=2100),
    year_to: int | None = Query(None, ge=MIN_YEAR, le=2100),
    trans_type: str | None = Query(None, max_length=20),
    hybrid_type: str | None = Query(None, max_length=20),
    min_clearance: int | None = Query(None, ge=0, le=500),
    hp_from: int | None = Query(None, ge=0, le=3000),
    hp_to: int | None = Query(None, ge=0, le=3000),
    max_cons: float | None = Query(None, ge=0, le=100),
    disp_from: float | None = Query(None, ge=0, le=10),
    disp_to: float | None = Query(None, ge=0, le=10),
    range_from: int | None = Query(None, ge=0, le=3000),
    acc_to: float | None = Query(None, ge=0, le=60),
    trunk_from: int | None = Query(None, ge=0, le=5000),
    length_to: int | None = Query(None, ge=0, le=8000),
    torque_from: int | None = Query(None, ge=0, le=3000),
    ncap_from: int | None = Query(None, ge=1, le=5),
    in_production: bool = False,
    market: Literal["all", "eu", "us"] = "all",
    sort: Literal["recommended", "reliability", "price", "hp", "acc", "cost", "tco", "newest"] = "recommended",
    group: bool = False,
    limit: int = Query(48, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    cars = scored(db)
    q_models = {(h["brand"], h.get("model")) for h in name_index(db).strong(q)} if q and q.strip() else set()
    f = {"q": q, "q_models": q_models, "brand": brand, "model": model, "year": year, "body": body, "fuel": fuel, "trans": trans,
         "drive": drive, "max_price": max_price, "in_production": in_production, "market": market,
         "year_from": year_from, "year_to": year_to, "trans_type": trans_type, "hybrid_type": hybrid_type,
         "min_clearance": min_clearance, "hp_from": hp_from, "hp_to": hp_to, "max_cons": max_cons,
         "disp_from": disp_from, "disp_to": disp_to, "range_from": range_from, "acc_to": acc_to, "trunk_from": trunk_from,
         "length_to": length_to, "torque_from": torque_from, "ncap_from": ncap_from}
    found = [c for c in cars if not passes(c, f)]
    if year:
        found = [with_year(c, year) for c in found]
    key = SORTS[sort]
    if year and sort == "price":  # sort by the price of a car of that year
        key = lambda c: c["price_for_year"] if c["price_for_year"] is not None else 1e12  # noqa: E731
    found.sort(key=key)
    versions = len(found)
    if group:
        found = group_by_generation(found)
    if sort == "recommended":
        found = diversify(found)
    return {"total": len(cars), "count": len(found), "versions": versions, "offset": offset, "limit": limit,
            "items": [{k: v for k, v in c.items() if k != "nhtsa"} for c in found[offset:offset + limit]]}  # details only


def as_of_year(car: dict[str, Any], year: int | None, env: Env | None = None) -> dict[str, Any]:
    """A copy of the car priced as a car of that production year (for comparison and TCO)."""
    if not year:
        return car
    if car["year_from"] and not car["year_from"] <= year <= car["year_to"]:
        raise HTTPException(422, f"{car['brand']} {car['model']} {car['name']} випускалася в {span(car['year_from'], car['year_to'], car.get('in_production', False))} роках")
    p = price_for_year(car, year)
    c = {**car, "for_year": year, "price_for_year": p}
    if p is not None:
        c["price"] = p
        e = env or Env.default()
        t = tco(c, Env(e.petrol, e.diesel, e.kwh, e.rate, 15000, 5, e.other, e.h2))  # same 5-year basis as the catalogue
        c["tco_5y"] = t.total if t else None
    return c


def with_year(car: dict[str, Any], year: int) -> dict[str, Any]:
    """A copy of the cached car with the estimated price for that production year."""
    return {**car, "for_year": year, "price_for_year": price_for_year(car, year)}


@router.get("/catalog/facets")
def facets(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Brands with their models, and the range of production years, for the catalogue filters."""
    def build() -> dict[str, Any]:
        cars = scored(db)
        brands: dict[str, set[str]] = {}
        for c in cars:
            brands.setdefault(c["brand"], set()).add(c["model"])
        years = [y for c in cars for y in (c["year_from"], c["year_to"]) if y]
        return {"brands": {b: sorted(m, key=str.casefold) for b, m in sorted(brands.items(), key=lambda kv: kv[0].casefold())},
                "year_min": min(years) if years else None, "year_max": max(years) if years else None}
    return catalog_cache.get(("facets",), build)


@router.get("/catalog/options")
def options(
    db: Session = Depends(get_db),
    brand: str | None = Query(None, max_length=80),
    model: str | None = Query(None, max_length=80),
    year: int | None = Query(None, ge=MIN_YEAR, le=2100),
    year_from: int | None = Query(None, ge=MIN_YEAR, le=2100),
    year_to: int | None = Query(None, ge=MIN_YEAR, le=2100),
    market: Literal["all", "eu", "us"] = "all",
    in_production: bool = False,
    body: str | None = None,
    fuel: str | None = None,
    hybrid_type: str | None = None,
    trans: Literal["any", "automatic", "manual"] | None = None,
    trans_type: str | None = None,
    drive: str | None = None,
) -> dict[str, Any]:
    """Which fuels, gearboxes, kinds of automatic and hybrid, drives and bodies exist for the chosen make, model and years,
    with the number of modifications for each, so the forms offer only what this model was really made with.
    Each list takes the other choices into account but not its own (a chosen CVT does not hide the other kinds of
    automatic). Without a make or model it covers the whole catalogue, so every kind is offered."""
    def base() -> list[dict[str, Any]]:
        f = {"brand": brand, "model": model, "year": year, "year_from": year_from, "year_to": year_to,
             "market": market, "in_production": in_production}
        return [c for c in scored(db) if not passes(c, f)]
    cars = catalog_cache.get(("options", brand, model, year, year_from, year_to, market, in_production), base)
    on = lambda v: v not in (None, "", "any")  # noqa: E731
    def ok(c: dict[str, Any], skip: set[str]) -> bool:
        if "body" not in skip and on(body) and c["body"] != body:
            return False
        if "fuel" not in skip and on(fuel) and c["fuel"] != fuel:
            return False
        if "fuel" not in skip and "hybrid" not in skip and on(hybrid_type) and c.get("hybrid_type") != hybrid_type:
            return False
        if "trans" not in skip and trans == "manual" and c["trans_type"] != "manual":
            return False
        if "trans" not in skip and trans == "automatic" and c["trans_type"] == "manual":
            return False
        if "trans" not in skip and "ttype" not in skip and on(trans_type) and trans_type != "automatic" and c["trans_type"] != trans_type:
            return False
        if "drive" not in skip and on(drive) and c["drive"] != drive:
            return False
        return True
    def count(skip: set[str], key: Any) -> dict[str, int]:
        out: dict[str, int] = {}
        for c in cars:
            if ok(c, skip):
                k = key(c)
                if k:
                    out[k] = out.get(k, 0) + 1
        return out
    return {
        "count": sum(1 for c in cars if ok(c, set())),
        "fuels": count({"fuel"}, lambda c: c["fuel"]),
        "hybrid_types": count({"hybrid"}, lambda c: c.get("hybrid_type")),
        "trans": count({"trans"}, lambda c: "manual" if c["trans_type"] == "manual" else "automatic"),
        "trans_types": count({"ttype"}, lambda c: None if c["trans_type"] == "manual" else c["trans_type"]),
        "drives": count({"drive"}, lambda c: c["drive"]),
        "bodies": count({"body"}, lambda c: c["body"]),
    }


def _model_row(brand: str, model: str, cars: list[dict[str, Any]]) -> dict[str, Any]:
    prices = [c["price"] for c in cars if c["price"] is not None]
    return {
        "brand": brand, "model": model,
        "generations": len({c["generation"] for c in cars}), "modifications": len(cars),
        "year_from": min((c["year_from"] for c in cars if c["year_from"]), default=None),
        "year_to": max((c["year_to"] for c in cars if c["year_to"]), default=None),
        "in_production": any(c.get("in_production") for c in cars),
        "price_min": min(prices, default=None), "price_max": max(prices, default=None),
        "bodies": sorted({c["body"] for c in cars}), "fuels": sorted({c["fuel"] for c in cars}),
    }


def directory(db: Session) -> dict[tuple[str, str], dict[str, Any]]:
    """Every brand and model since 1990 from the directory, with or without modifications in the catalogue."""
    def build() -> dict[tuple[str, str], dict[str, Any]]:
        q = select(Brand.name, Brand.country, Brand.alias, CarModel.name, CarModel.alias, CarModel.year_from,
                   CarModel.year_to, CarModel.body, CarModel.years_note, CarModel.wikidata).join(CarModel.brand)
        return {(b, m): {"brand": b, "country": country, "brand_alias": b_alias, "model": m, "alias": alias,
                         "year_from": yf, "year_to": yt, "body": body, "years_note": note, "wikidata": wd}
                for b, country, b_alias, m, alias, yf, yt, body, note, wd in db.execute(q)}
    return catalog_cache.get(("directory",), build)


def _directory_row(d: dict[str, Any] | None, cars: list[dict[str, Any]], brand: str, model: str) -> dict[str, Any]:
    """A model for the lists: the directory gives the production years of the whole model line,
    the catalogue gives generations, modifications and prices."""
    row = _model_row(brand, model, cars) if cars else {
        "brand": brand, "model": model, "generations": 0, "modifications": 0, "year_from": None, "year_to": None,
        "in_production": False, "price_min": None, "price_max": None, "bodies": [], "fuels": []}
    if d:
        if d["year_from"]:
            ongoing = d["year_to"] is None
            row.update(year_from=d["year_from"], year_to=max(this_year(), d["year_from"]) if ongoing else d["year_to"],
                       in_production=ongoing)
        if not row["bodies"] and d["body"]:
            row["bodies"] = [d["body"]]
        row.update(alias=d["alias"], years_note=d["years_note"], wikidata=d["wikidata"], country=d["country"])
    return row


@router.get("/brands")
def brands(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Every brand: country, how many models the directory knows and how many have modifications in the catalogue."""
    def build() -> list[dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for (b, _), d in directory(db).items():
            r = out.setdefault(b, {"brand": b, "country": d["country"], "alias": d["brand_alias"], "models": 0,
                                   "models_in_production": 0, "models_with_specs": 0, "modifications": 0})
            r["models"] += 1
            r["models_in_production"] += d["year_to"] is None and d["year_from"] is not None
        with_specs: dict[str, set[str]] = {}
        for c in scored(db):
            r = out.setdefault(c["brand"], {"brand": c["brand"], "country": None, "alias": None, "models": 0,
                                            "models_in_production": 0, "models_with_specs": 0, "modifications": 0})
            r["modifications"] += 1
            with_specs.setdefault(c["brand"], set()).add(c["model"])
        logos, dark = brand_logos(), brand_logos("logos-dark.json")
        for r in out.values():
            r["models_with_specs"] = len(with_specs.get(r["brand"], ()))
            r["logo"] = f"/api/art/logos/{logos[r['brand']]}" if r["brand"] in logos else None
            r["logo_dark"] = f"/api/art/logos/{dark[r['brand']]}" if r["brand"] in dark else None
        ctx = hint_ctx(db)
        for r in out.values():
            r["hint"] = explain_brand(r["brand"], ctx)
        return sorted(out.values(), key=lambda r: r["brand"].casefold())
    return catalog_cache.get(("brands",), build)


@router.get("/models")
def models(db: Session = Depends(get_db), brand: str | None = Query(None, max_length=80),
           with_specs: bool = False, market: Literal["all", "eu", "us"] = "all") -> list[dict[str, Any]]:
    """Every model since 1990: production years from the directory, generations, modifications and prices
    from the catalogue. with_specs=true keeps only models with modifications in the catalogue.
    market=eu|us counts only that market's modifications and keeps only models that have some."""
    def build() -> list[dict[str, Any]]:
        by: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for c in scored(db):
            if in_market(c, market):
                by.setdefault((c["brand"], c["model"]), []).append(c)
        d = directory(db)
        keys = sorted(set(by) | (set(d) if market == "all" else set()), key=lambda k: (k[0].casefold(), k[1].casefold()))
        return [_directory_row(d.get(k), by.get(k, []), *k) for k in keys]
    rows = catalog_cache.get(("models", market), build)
    out = [r for r in rows if (not brand or r["brand"] == brand) and (not with_specs or r["modifications"])]
    if brand:  # one brand's models: each tile can explain its model
        ctx = hint_ctx(db)
        out = [{**r, "hint": explain_model(r["brand"], r["model"], ctx)} for r in out]
    return out


@router.get("/models/{brand}/{model:path}")  # a model name may hold a slash ("440/460")
def model_page(brand: str, model: str, db: Session = Depends(get_db),
               market: Literal["all", "eu", "us"] = "all") -> dict[str, Any]:
    """One model: generations on a timeline with their modifications. A model known only from the
    directory comes back with an empty generations list. market=eu|us keeps that market's modifications;
    other_markets counts the ones left out."""
    every = [c for c in scored(db) if c["brand"] == brand and c["model"] == model]
    cars = [c for c in every if in_market(c, market)]
    d = directory(db).get((brand, model))
    if not every and d is None:
        raise HTTPException(404, f"Модель {brand} {model} не знайдено в каталозі")
    gens: dict[str, list[dict[str, Any]]] = {}
    for c in cars:
        gens.setdefault(c["generation"], []).append(c)
    ctx = hint_ctx(db)
    generations = sorted(
        ({"generation": g, "hint": explain_all_ctx(cs[0], ctx)["generation"], "year_from": min(c["year_from"] or 9999 for c in cs), "year_to": max(c["year_to"] or 0 for c in cs),
          "in_production": any(c.get("in_production") for c in cs),
          "modifications": sorted(cs, key=lambda c: (c["price"] is None, c["price"] or 0))} for g, cs in gens.items()),
        key=lambda g: g["year_from"])
    rel = [c for c in cars if c["reliability"] is not None]
    # without catalogue prices (Settings.show_prices) the yearly running costs pick the cheapest version
    own = "tco_5y" if any(c.get("tco_5y") is not None for c in cars) else "running_per_year"
    cheap = [c for c in cars if c.get(own) is not None]
    return {
        **_directory_row(d, cars, brand, model),
        "hint": explain_model(brand, model, ctx),
        "brand_hint": explain_brand(brand, ctx),
        "generations_list": generations,
        "most_reliable": max(rel, key=lambda c: c["reliability"])["slug"] if rel else None,
        "cheapest_to_own": min(cheap, key=lambda c: c[own])["slug"] if cheap else None,
        "other_models": [r["model"] for r in models(db, brand) if r["model"] != model],
        "other_markets": len(every) - len(cars),
    }


def name_index(db: Session) -> NameIndex:
    """Brands and models for typed search, rebuilt when the catalogue changes."""
    def build() -> NameIndex:
        d = directory(db)
        rows = []
        for r in models(db, None, False):
            dd = d.get((r["brand"], r["model"]), {})
            rows.append({"brand": r["brand"], "model": r["model"], "alias": r.get("alias"), "brand_alias": dd.get("brand_alias"),
                         "years": span(r["year_from"], r["year_to"], r.get("in_production", False)),
                         "modifications": r["modifications"]})
        return NameIndex(rows)
    return catalog_cache.get(("names",), build)


@router.get("/suggest")
def suggest(db: Session = Depends(get_db), q: str = Query("", max_length=80), brand: str | None = Query(None, max_length=80),
            limit: int = Query(10, ge=1, le=300)) -> list[dict[str, Any]]:
    """Brands and models for what a person types: Latin or Cyrillic, Ukrainian or Russian spelling, small typos,
    the wrong keyboard layout. With brand set, only that brand's models (an empty q lists them all)."""
    idx = name_index(db)
    if not q.strip():
        if brand:
            return [{"type": "model", "brand": it["brand"], "model": it["model"], "label": f"{it['brand']} {it['model']}",
                     "alias": it.get("alias"), "years": it["years"], "modifications": it["modifications"], "score": 0}
                    for it in idx.items if it["brand"] == brand]
        return [{"type": "brand", "brand": b, "label": b, "score": 0, "models": sum(1 for it in idx.items if it["brand"] == b)}
                for b in sorted(idx.brands, key=str.casefold)][:limit]
    return idx.suggest(q, min(limit, 30), brand)


@router.get("/cars/lookup")
def lookup(db: Session = Depends(get_db), q: str = Query("", max_length=100),
           limit: int = Query(20, ge=1, le=50)) -> list[dict[str, Any]]:
    """Light search for pickers: every word must match brand, model, generation, name or engine code."""
    words = q.lower().split()
    # names typed in Cyrillic, with typos or the wrong layout: models the name search recognises
    hits = name_index(db).strong(q) if q.strip() else []
    rank = {(h["brand"], h.get("model")): i for i, h in enumerate(hits)}
    found = []
    for c in scored(db):
        hay = f"{c['brand']} {c['model']} {c['generation']} {c['name']} {c['engine_code'] or ''}".lower()
        exact = all(w in hay for w in words)
        r = rank.get((c["brand"], c["model"]), rank.get((c["brand"], None)))
        if exact or r is not None:
            found.append(((0 if exact else 1, r if r is not None else 99), c))
    found.sort(key=lambda x: x[0])
    return [{k: c[k] for k in ("slug", "brand", "model", "generation", "name", "year_from", "year_to",
                               "in_production", "year_ref", "price", "body", "fuel")} for _, c in found[:limit]]


@router.get("/cars/{slug}")
def get_car(slug: str, db: Session = Depends(get_db),
            year: int | None = Query(None, ge=MIN_YEAR, le=2100)) -> dict[str, Any]:
    car = dict(pick(db, [slug])[0])  # copy: the cached dict is shared between requests
    car["years"] = list(range(car["year_from"], car["year_to"] + 1)) if car["year_from"] and car["year_to"] else []
    car["price_by_year"] = {str(y): price_for_year(car, y) for y in car["years"]}
    car["tco_defaults"] = default_inputs(car)
    if year:
        if car["years"] and year not in car["years"]:
            raise HTTPException(422, f"Ця модифікація випускалася в {span(car['year_from'], car['year_to'], car.get('in_production', False))} роках")
        car.update(for_year=year, price_for_year=price_for_year(car, year))
        if car["price_for_year"] is not None:
            car["tco_defaults"] = default_inputs({**car, "price": car["price_for_year"]})
    car["explain"] = explain_all_ctx(car, hint_ctx(db))
    return car


@router.get("/cars/{slug}/explain")
def car_explain(slug: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Plain-language hints on the gearbox, engine, body and generation code (for cards and lists)."""
    return explain_all_ctx(pick(db, [slug])[0], hint_ctx(db))


# Body types a buyer weighs against each other: a sedan and a liftback compete, a van and a sedan do not.
BODY_GROUP = {"sedan": "car", "liftback": "car", "hatch": "hatch", "wagon": "wagon", "crossover": "crossover",
              "minivan": "minivan", "van": "van", "pickup": "pickup"}
SIMILAR_FIELDS = ("slug", "brand", "model", "generation", "name", "year_from", "year_to", "in_production", "year_ref",
                  "body", "fuel", "trans_type", "transmission", "drive", "hp", "acc", "cons_pass", "cons_real", "reliability",
                  "price", "tco_5y", "running_per_year", "scores", "photo")


@router.get("/cars/{slug}/similar")
def similar(slug: str, db: Session = Depends(get_db), limit: int = Query(6, ge=1, le=12)) -> dict[str, Any]:
    """Alternatives of the same class and price (±30 %) from other models, closest price first,
    each with what it does better or worse than this car."""
    car = pick(db, [slug])[0]
    group = BODY_GROUP.get(car["body"])
    others = [c for c in scored(db)
              if c["slug"] != slug and (c["brand"], c["model"]) != (car["brand"], car["model"]) and BODY_GROUP.get(c["body"]) == group]
    if car["price"] is not None:
        lo, hi = car["price"] * 0.7, car["price"] * 1.3
        found = [c for c in others if c["price"] is not None and lo <= c["price"] <= hi]
        found.sort(key=lambda c: (abs(c["price"] - car["price"]), c["slug"]))
    else:
        # Without prices: the same class by size and power, from cars of overlapping production years.
        lo = hi = None
        if car["length"] is None or car["hp"] is None:
            return {"items": [], "price_band": None}
        y0, y1 = car["year_from"] or 0, car["year_to"] or this_year()

        def overlaps(c: dict[str, Any]) -> bool:
            return (c["year_from"] or 0) <= y1 and (c["year_to"] or this_year()) >= y0

        found = [c for c in others if c["length"] is not None and c["hp"] is not None and overlaps(c)
                 and abs(c["length"] - car["length"]) <= 200 and 0.75 <= c["hp"] / car["hp"] <= 1.33]
        found.sort(key=lambda c: (abs(c["length"] - car["length"]) / 200 + abs(c["hp"] / car["hp"] - 1) * 3, c["slug"]))
    # one modification per model, so the list shows different choices
    seen: set[tuple[str, str]] = set()
    picked = []
    for c in found:
        if (c["brand"], c["model"]) in seen:
            continue
        seen.add((c["brand"], c["model"]))
        picked.append(c)
        if len(picked) >= limit:
            break

    def delta(a: float | None, b: float | None) -> float | None:
        return None if a is None or b is None else a - b

    items = [{**{k: c.get(k) for k in SIMILAR_FIELDS},
              "diff": {"price": delta(c["price"], car["price"]), "tco_5y": delta(c.get("tco_5y"), car.get("tco_5y")),
                       "running_per_year": delta(c.get("running_per_year"), car.get("running_per_year")),
                       "reliability": delta(c["reliability"], car["reliability"]), "hp": delta(c["hp"], car["hp"])}}
             for c in picked]
    return {"items": items, "price_band": [lo, hi] if lo is not None else None}


@router.post("/compare")
def compare(body: CompareIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    env = body.env.to_env()
    cars = [as_of_year(c, body.years.get(c["slug"]), env) for c in pick(db, body.slugs, env)]
    equal = PRESETS["balanced"]["w"]
    totals = [weighted(c["scores"], equal)[0] for c in cars]
    summary = []
    for i, c in enumerate(cars):
        leads, weak = [], []
        for k, label in categories():
            vals = [x["scores"][k] for x in cars if x["scores"][k] is not None]
            v = c["scores"][k]
            if v is None or not vals:
                continue
            if v == max(vals):
                leads.append(label.lower())
            if v == min(vals) and len(set(vals)) > 1:
                weak.append(label.lower())
        summary.append({"slug": c["slug"], "score": totals[i], "leads": leads, "weak": weak, "tco_5y": c["tco_5y"]})
    best = max(range(len(cars)), key=lambda i: totals[i] or 0)
    return {"cars": cars, "table": comparison_table(cars, hint_ctx(db)), "summary": summary, "winner": cars[best]["slug"]}


def purchase_age(car: dict[str, Any]) -> int | None:
    """Age of the car when bought: from the chosen production year. Without catalogue prices the visitor types the
    price of a used car, so the catalogue's reference year stands in until a year is chosen."""
    year = car.get("for_year") or (None if get_settings().show_prices else car.get("year_ref"))
    if not year:
        return 0 if get_settings().show_prices else None  # a list price is the price of a new car
    return max(0, this_year() - year)


@router.post("/tco")
def tco_calc(body: TcoIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    env = body.env.to_env()
    cars = [as_of_year(c, body.years.get(c["slug"]), env) for c in pick(db, body.slugs)]
    results = []
    for c in cars:
        ov = body.overrides.get(c["slug"])
        r = tco(c, env, ov.to_overrides() if ov else None, Credit(**body.credit.model_dump()) if body.credit else None,
                age=purchase_age(c))
        results.append({"slug": c["slug"], "name": f"{c['brand']} {c['model']} {c['generation']} {c['name']}",
                        "defaults": default_inputs(c, env.rate, env.kasko or body.credit is not None),
                        "age": purchase_age(c), "consumption_real": c["cons_real"] is not None,
                        "estimated": [f for f in c.get("estimated", []) if f in ("maint_per_year", "repair_per_year")],
                        "unit": unit(c),
                        "year": c.get("for_year"), "year_ref": c["year_ref"],
                        "years": list(range(c["year_from"], c["year_to"] + 1)) if c["year_from"] and c["year_to"] else [],
                        "result": r.as_dict() if r else None})
    ok = sorted((r for r in results if r["result"]), key=lambda r: r["result"]["total"])
    cmp = None
    if len(ok) >= 2:
        cmp = {"cheapest": ok[0]["slug"], "most_expensive": ok[-1]["slug"],
               "difference": ok[-1]["result"]["total"] - ok[0]["result"]["total"]}
    return {"env": env.__dict__, "results": results, "comparison": cmp,
            "missing": [r["slug"] for r in results if not r["result"]]}


@router.post("/tco/scenarios")
def tco_scenarios(body: ScenariosIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    """What-if table for one car: the same calculation with one assumption changed at a time."""
    base_env = body.env.to_env()
    car = as_of_year(pick(db, [body.slug])[0], body.year, base_env)
    credit = Credit(**body.credit.model_dump()) if body.credit else None
    ov = body.overrides.to_overrides()
    age = purchase_age(car)
    base = tco(car, base_env, ov, credit, age=age)
    if base is None:
        raise HTTPException(422, "Для цієї модифікації бракує даних для розрахунку")

    def env_with(**kw: Any) -> Env:
        e = Env(**base_env.__dict__)
        for k, v in kw.items():
            setattr(e, k, v)
        return e

    def fuel_up(e: Env, k: float) -> Env:
        return env_with(petrol=e.petrol * k, diesel=e.diesel * k, kwh=e.kwh * k, h2=e.h2 * k)

    cases = [
        ("Як зараз", base_env, ov, 1.0),
        ("Пробіг 10 000 км на рік", env_with(km=10000), ov, 1.0),
        ("Пробіг 20 000 км на рік", env_with(km=20000), ov, 1.0),
        ("Пробіг 30 000 км на рік", env_with(km=30000), ov, 1.0),
        ("Пальне й електроенергія на 20 % дорожчі", fuel_up(base_env, 1.2), ov, 1.0),
        ("Ремонти вдвічі дорожчі (ризик)", base_env, ov, 2.0),
        ("Володіння 3 роки", env_with(years=3), ov, 1.0),
        ("Володіння 10 років", env_with(years=10), ov, 1.0),
    ]
    rows = []
    for label, e, o, rm in cases:
        r = tco(car, e, o, credit, age=age, repair_mult=rm)
        rows.append({"label": label, "years": e.years, "km_per_year": e.km, "total": r.total, "per_month": r.per_month,
                     "per_km": r.per_km, "diff_per_month": r.per_month - base.per_month})
    return {"slug": car["slug"], "name": f"{car['brand']} {car['model']} {car['generation']} {car['name']}",
            "year": car.get("for_year"), "rows": rows}


@router.post("/rating")
def rating(body: RatingIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    env = body.env.to_env()
    weights = dict(PRESETS[body.preset]["w"]) if body.preset in PRESETS else {}
    weights.update({k: max(0, min(10, v)) for k, v in body.weights.items() if k in dict(CATEGORIES)})
    if not weights:
        weights = dict(PRESETS["balanced"]["w"])
    f = body.filters.model_dump()
    ranked, excluded = [], []
    for c in scored(db, env):
        reasons = passes(c, f)
        if reasons:
            excluded.append({"slug": c["slug"], "name": f"{c['brand']} {c['model']} {c['name']}", "reasons": reasons})
            continue
        s, used = weighted(c["scores"], weights)
        ranked.append({"car": with_year(c, f["year"]) if f.get("year") else c, "score": s, "used": used})
    # A car scored on too few categories (no reliability, safety or running costs yet) must not outrank
    # a well-documented one: cars with data for at least 70 % of the weighted categories come first.
    needed = math.ceil(0.7 * sum(1 for k, _ in CATEGORIES if weights.get(k, 0) > 0))
    for r in ranked:
        r["enough_data"] = r["used"] >= needed
    ranked.sort(key=lambda r: (not r["enough_data"], -(r["score"] if r["score"] is not None else -1)))
    top = ranked[:body.limit]
    for r in top:  # explanations only for what is shown
        r["reasons"] = explain(r["car"], r["car"]["scores"], weights, r["used"], f.get("max_price"), env)
    return {"weights": weights, "ranked": top, "matched": len(ranked),
            "excluded": excluded[:100], "excluded_total": len(excluded)}


@router.post("/search/parse")
def search_parse(body: ParseIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    out = parse_query(body.q, Env.default().rate)
    if not get_settings().show_prices and out["filters"].pop("max_price", None) is not None:
        out["tags"] = [t for t in out["tags"] if not t.startswith("бюджет")]  # no prices to compare a budget with
    named = name_index(db).find_in_text(body.q)  # "тойота камри до 20 тисяч", "шкода дизель"
    if named:
        out["filters"].update(named)
        out["tags"].insert(0, " ".join(named.values()))
    return out


@router.post("/check")
def check(body: CheckIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    car = pick(db, [body.slug])[0]
    warnings = []
    if car["year_from"] and not car["year_from"] <= body.year <= car["year_to"]:
        warnings.append(f"Модифікація випускалася в {span(car['year_from'], car['year_to'], car.get('in_production', False))}, а в оголошенні вказано "
                        f"{body.year} рік. Уточніть покоління і двигун.")
    mv = listing.market_value(car, body.year, body.km, body.condition, this_year())
    return {
        "car": {"slug": car["slug"], "name": f"{car['brand']} {car['model']} {car['generation']} {car['name']}",
                "price": car["price"], "year_ref": car["year_ref"]},
        "vin": listing.decode_vin(body.vin, car["brand"], body.year),
        "market": mv,
        "verdict": listing.verdict(body.price, mv) if mv and body.price > 0 else None,
        "warnings": warnings,
        "checklist": listing.checklist(car, body.km),
        "disclaimer": "VIN не гарантує повної історії. Без підтверджених джерел сервіс не може стверджувати, "
                      "що авто не було в ДТП або що пробіг справжній.",
    }


assistant_limit = Counter("assistant", 60)


@router.post("/assistant")
def ask_assistant(body: AssistantIn, request: Request, db: Session = Depends(get_db)) -> dict[str, Any]:
    if body.messages[-1].role != "user":
        raise HTTPException(422, "Останнє повідомлення має бути від користувача")
    if body.messages[-1].text.strip() == "" or len(body.messages[-1].text) > 1000:
        raise HTTPException(422, "Запитання має містити від 1 до 1000 символів")
    ip = request.client.host if request.client else "unknown"
    fwd = request.headers.get("x-forwarded-for")
    if get_settings().trust_forwarded_for and fwd:
        ip = fwd.split(",")[0].strip()
    if assistant_limit.hit(ip) > get_settings().assistant_per_minute:
        raise HTTPException(429, "Забагато запитань за хвилину. Спробуйте трохи згодом.")
    cars = scored(db)
    history = [t.model_dump() for t in body.messages]
    try:
        out = assistant.ask_claude(history, cars)
    except assistant.AssistantUnavailable as e:
        out = assistant.answer_with_rules(body.messages[-1].text, cars, Env.default(),
                                          f"AI-помічник зараз недоступний ({e}). Показано підбір за правилами.")
    by = index(db)
    out["cars"] = [by[s] for s in out["cars"] if s in by]
    return out


@router.post("/customs")
def customs_calc(body: CustomsIn) -> dict[str, Any]:
    """Approximate customs clearance of an imported car; every rate can be overridden."""
    if body.production_year > this_year():
        raise HTTPException(422, "Рік випуску не може бути в майбутньому")
    try:
        return customs.calculate(
            price=body.price, currency=body.currency, delivery=body.delivery, production_year=body.production_year,
            fuel=body.fuel, cc=body.cc, battery_kwh=body.battery_kwh, eu_origin=body.eu_origin,
            eur_uah=body.eur_uah, usd_uah=body.usd_uah, current_year=this_year(),
            rates=customs.CustomsRates(**body.rates.model_dump()), include_pension=body.include_pension)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None


@router.get("/delivery/options")
def delivery_options() -> dict[str, Any]:
    return delivery.options()


@router.post("/delivery")
def delivery_calc(body: DeliveryIn) -> dict[str, Any]:
    """Approximate delivery to the Ukrainian border from a US auction or a European country."""
    try:
        return delivery.calculate(origin=body.origin, body=body.body, fuel=body.fuel, region=body.region, port=body.port,
                                  country=body.country, mode=body.mode, usd_uah=body.usd_uah, eur_uah=body.eur_uah,
                                  rates=delivery.DeliveryRates(**body.rates.model_dump()))
    except ValueError as e:
        raise HTTPException(422, str(e)) from None


def _brief(c: dict[str, Any], score: int | None = None) -> dict[str, Any]:
    out = {k: c.get(k) for k in ("slug", "brand", "model", "generation", "name", "year_from", "year_to", "year_ref", "price", "fuel",
                                 "displacement", "hp", "drive", "body", "market")}
    if score is not None:
        out["score"] = score
    return out


def identify(db: Session, raw: str, model: str | None = None, year: int | None = None, brand: str | None = None) -> dict[str, Any]:
    """What car a VIN belongs to and which catalogue modifications fit it (best first)."""
    d = vin.decode(raw)
    out: dict[str, Any] = {**d, "source": "vin", "online": None, "decoded": None, "candidates": [], "best": None,
                           "choose_model": [], "choose_brand": [], "model_options": []}
    if not d["valid"]:
        return out
    cars = scored(db)
    brands = sorted({c["brand"] for c in cars})
    online = vin.nhtsa(d["vin"], get_settings().vin_timeout) if get_settings().vin_online else None
    if online and not d["north_american"] and not d["check_digit_ok"]:
        online = {**online, "year": None}  # outside North America vPIC guesses the year from the 10th character
    out["online"] = online
    vds = d.get("descriptor") or {}
    b = brand or (online and vin.brand_of(online["make"], brands)) or (d["model"] or {}).get("brand")
    if not b and vds.get("models"):
        b = vds["models"][0]["brand"]
    if not b:
        known = [x for x in d["brands"] if x in brands]
        if len(known) == 1:
            b = known[0]
        else:
            out["choose_brand"] = known
            return out
    online_m = vin.online_model(b, online.get("model")) if online else None
    if online_m and not any(c["brand"] == b and vin.same_model(c["model"], online_m) for c in cars):
        online_m = None  # vPIC's name is not in the catalogue (Kia Optima = K5): the VIN tables decide
    m = model or online_m or (d["model"] or {}).get("model")
    y = year or (online and online.get("year")) or d["model_year"]
    gen = (d["model"] or {}).get("generation") or None
    if online_m:
        out["source"] = "nhtsa"
    elif vds.get("models"):
        out["source"] = "vin_tables"
    engine = vds.get("engine") or {}
    spec = {"displacement": engine.get("cc"), "fuel": engine.get("fuel"), "hp": engine.get("hp"), "drive": vds.get("drive")}
    if online:
        spec = {k: online.get(k) or spec.get(k) for k in ("displacement", "fuel", "hp", "drive")}
        spec |= {"trim": " ".join(x for x in (online.get("trim"), online.get("series")) if x) or None,
                 "trans": online.get("trans"), "battery": online.get("battery")}
    body = vds.get("body")
    hint = next((x["years"] for x in vds.get("models", []) if x["model"] == m), None)
    # several models share the code (VW 1K = Golf or Jetta): those the catalogue has, market of the VIN first
    home = "us" if d["north_american"] else "eu"
    fit: dict[str, int] = {}  # 2: sold only in the VIN's market, 1: everywhere, 0: elsewhere
    for c in cars:
        if c["brand"] == b:
            mk = c.get("market") or "eu"
            fit[c["model"]] = max(fit.get(c["model"], 0), 2 if mk == home else 1 if mk == "both" else 0)
    options = sorted((x for x in vds.get("models", []) if x["brand"] == b and x["model"] in fit), key=lambda x: -fit[x["model"]])
    if body and len(options) > 1:  # the body letter tells Megane (hatch, estate) from Scenic (MPV) and Fluence (sedan)
        shaped = [x for x in options if any(c["brand"] == b and c["model"] == x["model"] and c.get("body") == body for c in cars)]
        if shaped:
            options = shaped
    if not m and len(options) == 1:
        m, hint = options[0]["model"], options[0]["years"]
    if not m and len(options) > 1:
        out["model_options"] = [x["model"] for x in options]
        found = []
        for x in options:
            found += vin.match(cars, brand=b, model=x["model"], year=y, generation=x["generation"], north_american=d["north_american"],
                               exact_model=True, years_hint=x["years"], body=body, **spec)
        found.sort(key=lambda t: (-t[0], -(t[1].get("year_ref") or 0)))
        out["decoded"] = {"brand": b, "model": None, "year": y, "generation": None, **{k: spec.get(k) for k in ("displacement", "fuel", "hp", "drive")},
                          "trim": None, "body": body}
        out["choose_model"] = out["model_options"]
        out["candidates"] = [_brief(c, s) for s, c in found[:8]]
        return out
    found = vin.match(cars, brand=b, model=m, year=y, generation=gen, north_american=d["north_american"], exact_model=bool(model),
                      years_hint=hint, body=body, **spec)
    if not found and y and not d["north_american"] and not year:
        y = None  # outside North America the 10th character is not always the year
        found = vin.match(cars, brand=b, model=m, year=None, generation=gen, north_american=False, exact_model=bool(model),
                          years_hint=hint, body=body, **spec)
    if not found and m and not model:
        m = None  # the decoder's model name is not in the catalogue: let the user choose
    out["decoded"] = {"brand": b, "model": m, "year": y, "generation": gen, **{k: spec.get(k) for k in ("displacement", "fuel", "hp", "drive")},
                      "trim": online.get("trim") if online else None, "body": (online or {}).get("body") or body}
    if not m:
        out["choose_model"] = vin.models_for(cars, b, y)
        return out
    out["candidates"] = [_brief(c, s) for s, c in found]
    if found and found[0][0] >= 55 and (len(found) == 1 or found[0][0] - found[1][0] >= 6):
        out["best"] = found[0][1]["slug"]
    return out


@router.get("/vin/{raw}")
def vin_lookup(raw: str, db: Session = Depends(get_db), model: str | None = Query(None, max_length=80),
               brand: str | None = Query(None, max_length=80), year: int | None = Query(None, ge=1950, le=2100)) -> dict[str, Any]:
    """Decode a VIN and find the catalogue modifications it fits; model, brand and year narrow the search."""
    if len(raw) > 30:
        raise HTTPException(422, "VIN має містити 17 символів")
    return identify(db, raw, model, year, brand)


@router.get("/vin-history")
def vin_history(make: str = Query(..., min_length=2, max_length=40), model: str = Query(..., min_length=1, max_length=60),
                year: int = Query(..., ge=1981, le=2100)) -> dict[str, Any]:
    """NHTSA's record of the model in the US for one model year: recalls, owners' complaints, star ratings."""
    if not get_settings().vin_online:
        return {"make": make, "model": model, "year": year, "reachable": False, "recalls": None, "complaints": None, "ratings": []}
    return vin.history(make, model, year, get_settings().vin_timeout + 2)


@router.get("/auction/options")
def auction_options() -> dict[str, Any]:
    return {"damage": [{"key": k, "label": v[0]} for k, v in auction.DAMAGE.items()],
            "states": sorted(auction.STATE_REGION), "ports": delivery.options()["ports"],
            "extras": {"broker": 400, "certification": 250, "registration": 150, "margin_pct": 10}}


@router.post("/auction")
def auction_calc(body: AuctionIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Total cost in Ukraine of a car bought at a US auction, the likely winning bid and the highest sensible bid."""
    car = pick(db, [body.slug])[0]
    year = body.year or car.get("year_ref") or this_year()
    warnings = []
    if car.get("year_from") and not car["year_from"] - 1 <= year <= (car.get("year_to") or max_year()):
        warnings.append(f"{car['brand']} {car['model']} {car['name']} випускалася в "
                        f"{span(car['year_from'], car['year_to'], car.get('in_production', False))} роках, а вказано {year}.")
    region = body.region or auction.STATE_REGION.get((body.state or "").upper()) or "northeast"
    km = round(body.odometer_mi * 1.609) if body.odometer_mi is not None else 15000 * max(0, this_year() - year)
    mv = listing.market_value(car, year, km, "good", this_year())
    if body.market_price:
        mv = {"value": body.market_price, "low": body.market_price, "high": body.market_price, "expected_km": km,
              "mileage_adj": 0.0, "entered": True}
    extras = auction.Extras(body.broker, body.certification, body.registration, body.margin_pct)
    try:
        est = auction.estimate(auction=body.auction, car=car, year=year, market_value=mv["value"] if mv else None, region=region,
                               port=body.port, damage=body.damage, run_drive=body.run_drive, clean_title=body.clean_title,
                               retail_value=body.retail_value, bid=body.bid, usd_uah=body.usd_uah, eur_uah=body.eur_uah,
                               current_year=this_year(), extras=extras, fees_override=body.fees_override,
                               delivery_override=body.delivery_override)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    if not mv:
        warnings.append("Впишіть ринкову ціну такого авто в Україні, щоб порахувати рекомендовану ставку."
                        if not get_settings().show_prices else
                        "Для цієї модифікації немає ринкової ціни, тож рекомендовану ставку не пораховано.")
    return {"car": _brief(car), "year": year, "km": km, "region": region, "market": mv, **est, "warnings": warnings,
            "links": auction.lot_links(body.auction, body.lot, vin.clean(body.vin or "") or None),
            "disclaimer": "Орієнтовний розрахунок. Збори аукціонів, фрахт і ставки мита змінюються; ціна ремонту не врахована. "
                          "Остаточну суму уточнюйте на сторінці лоту та в брокера."}


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
