"""Category scores 0–100 and the weighted rating Score = Σ(wᵢ × sᵢ) / Σwᵢ.

Reliability and comfort are absolute expert indices; the other categories are
normalised min–max across the catalogue (10 = worst, 100 = best).
Mandatory criteria (budget, gearbox, …) are filters, never part of the score.
"""

from typing import Any

from ..years import span
from ..config import get_settings
from .calc import Car, Env, cost_per_100km, price_for_year, running_per_year, tco

CATEGORIES: list[tuple[str, str]] = [
    ("economy", "Економічність"),
    ("dynamics", "Динаміка"),
    ("reliability", "Надійність"),
    ("comfort", "Комфорт"),
    ("safety", "Безпека"),
    ("practicality", "Практичність"),
    ("tco", "Вартість володіння"),
]


def categories() -> list[tuple[str, str]]:
    """Category labels as shown: without prices the "tco" category counts only the yearly running costs."""
    if get_settings().show_prices:
        return CATEGORIES
    return [(k, "Витрати на утримання" if k == "tco" else label) for k, label in CATEGORIES]


LOWER_BETTER = {"economy", "dynamics", "tco"}
ABSOLUTE = {"reliability", "comfort"}

PRESETS: dict[str, dict[str, Any]] = {
    "balanced": {"name": "Збалансовано", "w": dict(economy=5, dynamics=5, reliability=5, comfort=5, safety=5, practicality=5, tco=5)},
    "city": {"name": "Місто", "w": dict(economy=9, dynamics=3, reliability=7, comfort=5, safety=5, practicality=4, tco=8)},
    "highway": {"name": "Траса", "w": dict(economy=6, dynamics=7, reliability=7, comfort=9, safety=7, practicality=4, tco=5)},
    "family": {"name": "Сім’я", "w": dict(economy=5, dynamics=3, reliability=8, comfort=7, safety=10, practicality=9, tco=6)},
    "sport": {"name": "Активне водіння", "w": dict(economy=3, dynamics=10, reliability=5, comfort=5, safety=6, practicality=3, tco=3)},
    "budget": {"name": "Мінімальні витрати", "w": dict(economy=8, dynamics=2, reliability=8, comfort=3, safety=4, practicality=4, tco=10)},
    # For off-road the quick pick also sets all-wheel drive and a ground clearance of 180 mm or more (shown and editable).
    "offroad": {"name": "Бездоріжжя", "w": dict(economy=3, dynamics=4, reliability=10, comfort=4, safety=6, practicality=9, tco=5),
                "filters": {"drive": "AWD", "min_clearance": 180}},
    "travel": {"name": "Подорожі", "w": dict(economy=7, dynamics=5, reliability=8, comfort=9, safety=8, practicality=8, tco=5)},
    "work": {"name": "Робота й вантажі", "w": dict(economy=6, dynamics=2, reliability=9, comfort=3, safety=4, practicality=10, tco=8)},
    "first": {"name": "Перше авто", "w": dict(economy=8, dynamics=2, reliability=9, comfort=4, safety=9, practicality=4, tco=9)},
}


def raw_metrics(car: Car, env: Env) -> dict[str, float | None]:
    five = Env(env.petrol, env.diesel, env.kwh, env.rate, 15000, 5, env.other, env.h2)
    t = tco(car, five)
    trunk, clr, wb = car.get("trunk"), car.get("clearance"), car.get("wheelbase")
    return {
        "economy": cost_per_100km(car, env),
        "dynamics": car.get("acc"),
        "reliability": car.get("reliability"),
        "comfort": car["comfort"] * 10 if car.get("comfort") is not None else None,
        "safety": car["ncap"] * 12 + (car.get("airbags") or 0) * 2 + len(car.get("assists") or []) * 3
        if car.get("ncap") is not None else None,
        # Cargo volume counts up to 900 l, so a van's 6 m³ does not squash every other car to zero.
        "practicality": min(trunk, 900) / 600 * 50 + clr / 210 * 25 + wb / 2900 * 25
        if None not in (trunk, clr, wb) else None,
        "tco": (t.total if t else None) if get_settings().show_prices else running_per_year(car, env),
    }


def compute_scores(cars: list[Car], env: Env) -> dict[str, dict[str, int | None]]:
    raw = {c["slug"]: raw_metrics(c, env) for c in cars}
    scores: dict[str, dict[str, int | None]] = {c["slug"]: {} for c in cars}
    for key, _ in CATEGORIES:
        vals = [r[key] for r in raw.values() if r[key] is not None]
        lo, hi = (min(vals), max(vals)) if vals else (0, 0)
        for slug, r in raw.items():
            v = r[key]
            if v is None:
                scores[slug][key] = None
            elif key in ABSOLUTE:
                scores[slug][key] = round(max(0, min(100, v)))
            else:
                n = 1.0 if hi == lo else (v - lo) / (hi - lo)
                if key in LOWER_BETTER:
                    n = 1 - n
                scores[slug][key] = round(10 + 90 * n)
    return scores


def weighted(score: dict[str, int | None], weights: dict[str, float]) -> tuple[int | None, int]:
    """Returns (score, number of categories actually used)."""
    s = ws = 0.0
    used = 0
    for key, _ in CATEGORIES:
        v, w = score.get(key), weights.get(key, 0)
        if v is not None and w > 0:
            s += w * v
            ws += w
            used += 1
    return (round(s / ws) if ws else None), used


def range_km(car: Car) -> int | None:
    """Worked-out range on a full tank or charge (the same figure the catalogue shows)."""
    from .calc import real_range_km
    r = car.get("range_km") if "range_km" in car else real_range_km(car)
    return round(r) if r else None


def passes(car: Car, f: dict[str, Any]) -> list[str]:
    """Mandatory filters. Returns the reasons a car is excluded (empty list = passes)."""
    reasons: list[str] = []
    year = f.get("year")
    if year and car.get("year_from") and not car["year_from"] <= year <= (car.get("year_to") or year):
        reasons.append(f"не випускалася у {year} році ({span(car['year_from'], car['year_to'], car.get('in_production', False))})")
    max_price = f.get("max_price") if get_settings().show_prices else None
    if max_price and not reasons:
        # With a year chosen the budget is compared with the price of a car of that year.
        price = price_for_year(car, year) if year else car.get("price")
        if price is None:
            reasons.append("немає даних про ціну")
        elif price > max_price:
            reasons.append(f"ціна ${price:,.0f} перевищує бюджет ${max_price:,.0f}".replace(",", " "))
    if f.get("body") not in (None, "", "any") and car["body"] != f["body"]:
        reasons.append("інший тип кузова")
    if f.get("fuel") not in (None, "", "any") and car["fuel"] != f["fuel"]:
        reasons.append("інший тип палива")
    ht = f.get("hybrid_type")
    if ht not in (None, "", "any") and car.get("hybrid_type") != ht:
        reasons.append("інший тип гібриду" if car["fuel"] == "hybrid" else "не гібрид")
    if f.get("trans") == "manual" and car["trans_type"] != "manual":
        reasons.append("не механічна КПП")
    if f.get("trans") == "automatic" and car["trans_type"] == "manual":
        reasons.append("механічна КПП")
    tt = f.get("trans_type")
    if tt not in (None, "", "any") and car["trans_type"] != tt and not (tt == "automatic" and car["trans_type"] != "manual"):
        reasons.append("інший тип коробки")
    lo, hi = f.get("year_from"), f.get("year_to")
    if (lo or hi) and car.get("year_from"):
        end = car.get("year_to") or max(car["year_from"], hi or lo or 0)
        if (lo and end < lo) or (hi and car["year_from"] > hi):
            reasons.append(f"не випускалася у {lo or '…'}–{hi or '…'} роках ({span(car['year_from'], car['year_to'], car.get('in_production', False))})")
    mc = f.get("min_clearance")
    if mc and car.get("clearance") is not None and car["clearance"] < mc:
        reasons.append(f"кліренс {car['clearance']} мм, потрібно від {mc} мм")
    lo_hp, hi_hp = f.get("hp_from"), f.get("hp_to")
    if (lo_hp or hi_hp) and car.get("hp") is not None and ((lo_hp and car["hp"] < lo_hp) or (hi_hp and car["hp"] > hi_hp)):
        reasons.append(f"потужність {car['hp']} к.с.")
    d_lo, d_hi = f.get("disp_from"), f.get("disp_to")  # litres; the catalogue keeps cm³
    if d_lo or d_hi:
        cc = car.get("displacement")
        if not cc:
            reasons.append("немає даних про об’єм двигуна (або електромобіль)")
        elif (d_lo and cc < d_lo * 1000 - 50) or (d_hi and cc > d_hi * 1000 + 50):
            reasons.append(f"об’єм {cc / 1000:.1f} л")
    def at_least(key: str, field: str, what: str, unit: str) -> None:
        need = f.get(key)
        if need:
            v = car.get(field)
            if v is None:
                reasons.append(f"немає даних: {what}")
            elif v < need:
                reasons.append(f"{what} {v:g} {unit}, потрібно від {need:g}")
    at_least("trunk_from", "trunk", "багажник", "л")
    at_least("torque_from", "torque", "крутний момент", "Н·м")
    at_least("ncap_from", "ncap", "Euro NCAP", "★")
    if f.get("acc_to"):
        v = car.get("acc")
        if v is None:
            reasons.append("немає даних про розгін")
        elif v > f["acc_to"]:
            reasons.append(f"розгін {v:g} с, потрібно до {f['acc_to']:g} с")
    if f.get("length_to"):
        v = car.get("length")
        if v is None:
            reasons.append("немає даних про довжину")
        elif v > f["length_to"]:
            reasons.append(f"довжина {v} мм, потрібно до {f['length_to']} мм")
    if f.get("range_from"):
        v = range_km(car)
        if v is None:
            reasons.append("немає даних для запасу ходу")
        elif v < f["range_from"]:
            reasons.append(f"запас ходу ≈{v} км, потрібно від {f['range_from']} км")
    mx = f.get("max_cons")
    if mx:  # litres (or kWh for electric cars) per 100 km: the real figure when known, else the official one
        cons = car.get("cons_real") if car.get("cons_real") is not None else car.get("cons_pass")
        if cons is None:
            reasons.append("немає даних про витрату")
        elif cons > mx:
            reasons.append(f"витрата {cons:g} на 100 км, потрібно до {mx:g}")
    if f.get("drive") not in (None, "", "any") and car["drive"] != f["drive"]:
        reasons.append("інший привід")
    if f.get("in_production") and not car.get("in_production"):
        reasons.append("уже не випускається")
    if f.get("market") in ("eu", "us") and car.get("market") not in (f["market"], "both"):
        reasons.append("продається на іншому ринку")
    if f.get("brand") and car["brand"] != f["brand"]:
        reasons.append("інша марка")
    if f.get("model") and car["model"] != f["model"]:
        reasons.append("інша модель")
    q = (f.get("q") or "").strip().lower()
    if q:
        hay = " ".join(str(car.get(k) or "") for k in ("brand", "model", "generation", "name", "engine_code")).lower()
        named = f.get("q_models") or set()  # "камри", "октавія": recognised by the name search
        if q not in hay and (car["brand"], car["model"]) not in named and (car["brand"], None) not in named:
            reasons.append("не збігається з пошуком")
    return reasons


def explain(car: Car, score: dict[str, int | None], weights: dict[str, float], used: int,
            max_price: float | None, env: Env) -> list[dict[str, str]]:
    """Concrete reasons behind a rank, not just the total."""
    labels = dict(categories())
    out: list[dict[str, str]] = []
    strong = sorted(
        (k for k, _ in CATEGORIES if (score.get(k) or 0) >= 70 and weights.get(k, 0) >= 5),
        key=lambda k: -weights[k] * (score[k] or 0),
    )[:3]
    for k in strong:
        extra = ""
        if k == "economy":
            c100 = cost_per_100km(car, env)
            extra = f" (${c100:.2f} на 100 км)" if c100 else ""
        elif k == "reliability":
            extra = f" (упевненість {car.get('reliability_confidence') or '—'})"
        out.append({"kind": "plus", "text": f"{labels[k]}: {score[k]}/100{extra}"})
    weak = sorted((k for k, _ in CATEGORIES if score.get(k) is not None and score[k] < 45 and weights.get(k, 0) >= 5),
                  key=lambda k: score[k])[:2]
    for k in weak:
        out.append({"kind": "minus", "text": f"Слабке місце: {labels[k].lower()} {score[k]}/100"})
    price = car.get("price_for_year", car.get("price"))
    if max_price and price is not None:
        out.append({"kind": "note", "text": f"Запас бюджету: ${max_price - price:,.0f}".replace(",", " ")})
    if used < sum(1 for k, _ in CATEGORIES if weights.get(k, 0) > 0):
        out.append({"kind": "note", "text": "Оцінено не за всіма категоріями: бракує даних"})
    if car.get("reliability_confidence") == "низька":
        out.append({"kind": "note", "text": "Модифікація нова, оцінка надійності попередня"})
    return out
