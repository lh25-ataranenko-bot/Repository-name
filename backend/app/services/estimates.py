"""Running-cost estimates for modifications without maintenance and repair data.

Many catalogue entries have only the basic specs. Without yearly maintenance and repair costs the cost of
ownership cannot be calculated. For those cars the costs are estimated from the cars that do have the data:
for each fuel type, cost = a × price^b, fitted on log values (cheaper cars cost less to run, but not
proportionally less). The fit is redone on every catalogue load, so it improves as real data is added.

The estimate is used only within the price range it was fitted on (up to 1.5× the dearest fitted car):
it says nothing reliable about a $300 000 supercar. Estimated fields are listed in car["estimated"],
shown as «оцінка за класом» and can be replaced with the user's own figures in the calculator.
"""

import json
import math
import statistics
from functools import lru_cache
from pathlib import Path
from typing import Any

FIELDS = ("maint_per_year", "repair_per_year")
MIN_SAMPLES = 8
# A fuel with too few cars of its own borrows the fit of a similar drivetrain: a fuel-cell car is driven by an
# electric motor through a reducer, like an EV (the fuel-cell stack itself is listed as a typical fault).
SIMILAR = {"hydrogen": "electric"}


def fit(cars: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, float]]:
    model: dict[tuple[str, str], dict[str, float]] = {}
    for field in FIELDS:
        for fuel in {c["fuel"] for c in cars}:
            pts = [(math.log(c["price"]), math.log(c[field])) for c in cars
                   if c["fuel"] == fuel and c.get("price") and c.get(field) and field not in c.get("estimated", [])]
            if len(pts) < MIN_SAMPLES:
                continue
            xs, ys = zip(*pts)
            mx, my = statistics.fmean(xs), statistics.fmean(ys)
            sxx = sum((x - mx) ** 2 for x in xs)
            if sxx == 0:
                continue
            b = sum((x - mx) * (y - my) for x, y in pts) / sxx
            model[(field, fuel)] = {"a": my - b * mx, "b": b, "lo": math.exp(min(xs)) * 0.8, "hi": math.exp(max(xs)) * 1.5}
    return model


def apply(cars: list[dict[str, Any]], model: dict[tuple[str, str], dict[str, float]]) -> int:
    """Fills missing running costs in place; returns how many cars got an estimate."""
    n = 0
    for c in cars:
        price = c.get("price")
        done = []
        for field in FIELDS:
            m = model.get((field, c["fuel"])) or model.get((field, SIMILAR.get(c["fuel"], "")))
            if c.get(field) is None and price and m and m["lo"] <= price <= m["hi"]:
                c[field] = round(math.exp(m["a"]) * price ** m["b"] / 10) * 10
                done.append(field)
        if done:
            c.setdefault("estimated", []).extend(done)
            n += 1
    return n


def estimate_running_costs(cars: list[dict[str, Any]]) -> int:
    return apply(cars, fit(cars))


# Curb weight where the catalogue has none. Checked against entries that do have a weight:
# from versions of the same generation the median error is ~2 % (9 in 10 within 8 %); from the
# same model within 8 years ~4 %; from the body type and outer size ~6 % (9 in 10 within 15 %).
WEIGHT_BASIS = {"generation": "за іншими версіями покоління", "model": "за іншими поколіннями моделі",
                "size": "за типом кузова й габаритами"}


def _volume(c: dict[str, Any]) -> float | None:
    if c.get("length") and c.get("width") and c.get("height"):
        return math.log(c["length"] * c["width"] * c["height"] / 1e9)
    return None


def fit_size(cars: list[dict[str, Any]]) -> dict[str, tuple[float, float, dict[str, float]]]:
    """log(weight) = a + b·log(outer volume) + a fuel offset, per body type."""
    out = {}
    real = [c for c in cars if c.get("weight") and _volume(c) is not None and "weight" not in c.get("estimated", [])]
    for body in {c["body"] for c in real}:
        pts = [c for c in real if c["body"] == body]
        if len(pts) < 30:
            continue
        xs = [_volume(c) for c in pts]
        ys = [math.log(c["weight"]) for c in pts]
        mx, my = statistics.fmean(xs), statistics.fmean(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx == 0:
            continue
        b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        a = my - b * mx
        offsets = {}
        for fuel in {c["fuel"] for c in pts}:
            res = [y - (a + b * x) for c, x, y in zip(pts, xs, ys) if c["fuel"] == fuel]
            offsets[fuel] = statistics.median(res) if len(res) >= 10 else 0.0
        out[body] = (a, b, offsets)
    return out


def estimate_weights(cars: list[dict[str, Any]]) -> int:
    """Fills missing curb weights in place, marks them in car["estimated"] and car["weight_basis"]."""
    by_gen: dict[tuple, list[dict[str, Any]]] = {}
    by_model: dict[tuple, list[dict[str, Any]]] = {}
    for c in cars:
        if c.get("weight"):
            by_gen.setdefault((c["brand"], c["model"], c["generation"], c["fuel"]), []).append(c)
            by_model.setdefault((c["brand"], c["model"], c["fuel"]), []).append(c)
    size = fit_size(cars)
    n = 0
    for c in cars:
        if c.get("weight"):
            continue
        w, basis = None, None
        sib = by_gen.get((c["brand"], c["model"], c["generation"], c["fuel"]))
        if sib:
            same = [x for x in sib if x.get("drive") == c.get("drive") and x.get("body") == c.get("body")] or sib
            w, basis = statistics.median(x["weight"] for x in same), "generation"
        if w is None and c.get("year_from"):
            sib = [x for x in by_model.get((c["brand"], c["model"], c["fuel"]), [])
                   if x.get("year_from") and abs(x["year_from"] - c["year_from"]) <= 8]
            if sib:
                w, basis = statistics.median(x["weight"] for x in sib), "model"
        if w is None and c.get("body") in size and _volume(c) is not None:
            a, b, off = size[c["body"]]
            w, basis = math.exp(a + b * _volume(c) + off.get(c["fuel"], 0.0)), "size"
        if w is None:
            continue
        c["weight"] = int(round(w / 10) * 10)
        c["weight_basis"] = WEIGHT_BASIS[basis]
        c.setdefault("estimated", []).append("weight")
        n += 1
    return n


NCAP_SOURCES = Path(__file__).parents[1] / "seed" / "ncap_sources.json"


@lru_cache(maxsize=1)
def _ncap_sources() -> dict[str, list]:
    try:
        return json.loads(NCAP_SOURCES.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def mark_ncap_sources(cars: list[dict]) -> None:
    """Where each Euro NCAP rating comes from (see scripts/catalog/ncap_import.py): the euroncap.com assessment page
    or the public dataset collected from it. A rating with no source (older demo values) is shown as reference only,
    unless an editor verified the entry; a rating an editor changed no longer matches and loses its source."""
    src = _ncap_sources()
    for c in cars:
        s = src.get(c["slug"])
        c["ncap_source"] = s[2] if s and c.get("ncap") == s[0] and c.get("ncap_year") == s[1] else None
        c["ncap_reference"] = c.get("ncap") is not None and not c["ncap_source"] and c.get("status") != "verified"


NHTSA_STATS = Path(__file__).parents[1] / "seed" / "nhtsa_stats.json"
# NHTSA complaint systems, in Ukrainian
NHTSA_SYSTEMS = {
    "ENGINE": "Двигун", "ENGINE AND ENGINE COOLING": "Двигун і охолодження", "POWER TRAIN": "Трансмісія",
    "FUEL/PROPULSION SYSTEM": "Паливна система", "HYBRID PROPULSION SYSTEM": "Гібридна установка",
    "ELECTRICAL SYSTEM": "Електрика", "STEERING": "Кермо", "SERVICE BRAKES": "Гальма", "SERVICE BRAKES, HYDRAULIC": "Гальма",
    "AIR BAGS": "Подушки безпеки", "SUSPENSION": "Підвіска", "STRUCTURE": "Кузов", "VEHICLE SPEED CONTROL": "Круїз-контроль",
    "VISIBILITY": "Оглядовість (скло, двірники)", "VISIBILITY/WIPER": "Двірники", "EXTERIOR LIGHTING": "Зовнішнє освітлення",
    "SEAT BELTS": "Ремені безпеки", "SEATS": "Сидіння", "WHEELS": "Колеса", "TIRES": "Шини", "LATCHES/LOCKS/LINKAGES": "Замки",
    "FORWARD COLLISION AVOIDANCE": "Автоматичне гальмування", "LANE DEPARTURE": "Утримання смуги",
    "BACK OVER PREVENTION": "Камера / парктронік", "PARKING BRAKE": "Стоянкове гальмо", "UNKNOWN OR OTHER": "Інше",
    "EQUIPMENT": "Обладнання", "ELECTRONIC STABILITY CONTROL (ESC)": "Система стабілізації", "ELECTRONIC STABILITY CONTROL": "Система стабілізації",
    "COMMUNICATION": "Мультимедіа і зв'язок", "INTERIOR LIGHTING": "Освітлення салону", "TRACTION CONTROL SYSTEM": "Антипробуксовка",
}


@lru_cache(maxsize=1)
def _nhtsa() -> dict[str, dict]:
    try:
        return json.loads(NHTSA_STATS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def attach_nhtsa(cars: list[dict]) -> None:
    """Owners' complaints and recalls in the US (NHTSA, see scripts/catalog/nhtsa_import.py) for the generation, when
    this version was made in the model years they cover."""
    stats = _nhtsa()
    for c in cars:
        s = stats.get(f"{c['brand']}|{c['model']}|{c['generation']}")
        if s and (c.get("year_from") or 9999) <= s["years"][1] and (c.get("year_to") or 9999) >= s["years"][0]:
            n = s["complaints"] or 1
            c["nhtsa"] = {
                "complaints": s["complaints"], "years": s["years"], "crash": s["crash"], "fire": s["fire"],
                "systems": [{"name": NHTSA_SYSTEMS.get(k, k.capitalize()), "share": round(v / n, 3)} for k, v in s["systems"]],
                "recalls_total": s["recalls_total"],
                "recalls": [{"id": r["id"], "year": r["year"],
                             "component": NHTSA_SYSTEMS.get(r["component"].split(":")[0], r["component"].split(":")[0].capitalize())
                             + (": " + r["component"].split(":", 1)[1].lower() if ":" in r["component"] else "")}
                            for r in s["recalls"]],
                "page": s["page"],
            }
        else:
            c["nhtsa"] = None
