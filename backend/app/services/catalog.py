"""Loads modifications as plain dicts and builds the comparison table."""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from .explain import explain_all_ctx
from .markets import market_of
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from ..models import CarModel, CarPhoto, Generation, Modification, Review
from ..config import get_settings
from .calc import Car, Env, cost_per_100km, real_range_km, running_per_year, tco
from .estimates import attach_nhtsa, estimate_running_costs, estimate_weights, mark_ncap_sources
from .scoring import compute_scores
from ..years import span, this_year

FUEL = {"petrol": "Бензин", "diesel": "Дизель", "hybrid": "Гібрид", "electric": "Електро", "hydrogen": "Водень"}
BODY = {"sedan": "Седан", "liftback": "Ліфтбек", "crossover": "Кросовер", "hatch": "Хетчбек", "wagon": "Універсал", "minivan": "Мінівен", "van": "Фургон", "pickup": "Пікап",
        "coupe": "Купе", "cabrio": "Кабріолет / родстер"}
DRIVE = {"FWD": "Передній", "RWD": "Задній", "AWD": "Повний"}
TRANS = {"auto": "Автомат (АКП)", "robot": "Робот (DSG/DCT)", "cvt": "Варіатор", "manual": "Механіка", "reducer": "Редуктор (електро)"}
ASSIST = {"AEB": "Автоматичне гальмування", "LKA": "Утримання смуги", "ACC": "Адаптивний круїз",
          "BSM": "Контроль сліпих зон", "RCTA": "Попередження при виїзді заднім ходом"}
STATUS = {"verified": "Перевірено", "partial": "Частково перевірено", "unverified": "Не перевірено"}

FIELDS = [c.key for c in Modification.__table__.columns if c.key not in ("id", "generation_id")]


def to_dict(m: Modification) -> Car:
    d = {k: getattr(m, k) for k in FIELDS}
    d["updated_at"] = m.updated_at.isoformat() if m.updated_at else None
    d["brand"], d["model"], d["generation"] = m.brand_name, m.model_name, m.generation_name
    d["issues"] = [{"part": i.part, "frequency": i.frequency, "cost": i.cost} for i in m.issues]
    d["assists"] = list(m.assists or [])
    d["market"] = market_of(d)
    # No end year = still in production: the year list then reaches the current year, every year anew.
    d["in_production"] = bool(m.year_from) and m.year_to is None
    if d["in_production"]:
        d["year_to"] = max(this_year(), m.year_from)
    return d


_ART = Path(__file__).resolve().parent.parent / "static" / "art"


@lru_cache(maxsize=4)
def brand_logos(name: str = "logos.json") -> dict[str, str]:
    """Make → emblem file under /api/art/logos (scripts/art/build_logos.py); makes without one are absent.
    logos-dark.json lists the light versions of dark emblems, for the dark theme."""
    f = _ART / name
    return json.loads(f.read_text()) if f.exists() else {}


_TR = dict(zip("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя", ["a", "b", "v", "h", "g", "d", "e", "ie", "zh", "z", "y", "i", "i", "i",
              "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh", "shch", "", "iu", "ia"]))


def art_slug(*parts: str) -> str:
    """File name of a car picture: make, model and generation in ASCII (the photo list's «Назва файлу»)."""
    s = "".join(_TR.get(ch, ch) for ch in " ".join(parts).lower().replace("+", " plus ").replace("–", "-").replace("—", "-"))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def car_pictures() -> dict[str, list[int]]:
    """Slug → [width, height] of the cut-out pictures under /api/art/cars (scripts/art/car_pictures.py)."""
    f = _ART / "cars.json"
    return json.loads(f.read_text()) if f.exists() else {}


def attach_car_art(cars: list[Car]) -> None:
    """The generation's own picture, else one for the whole model; the body-type picture is drawn otherwise."""
    pics = car_pictures()
    for c in cars:
        c["car_art"] = None
        for s in (art_slug(c["brand"], c["model"], c["generation"]), art_slug(c["brand"], c["model"])):
            if s in pics:
                w, h = pics[s]
                c["car_art"] = {"url": f"/api/art/cars/{s}.webp", "w": w, "h": h}
                break


# Kinds of hybrid. Read from the modification's name, gearbox and battery, since the catalogue has no field for it:
# mild (48 V and similar: the engine always drives), full parallel (an electric motor inside a normal automatic,
# DSG/DCT), full series-parallel (power-split or e-CVT: Toyota, Lexus, Ford, Honda e:HEV, Nissan e-Power),
# plug-in (a battery charged from the socket) and range-extended (an engine only charges the battery).
HYBRID = {"mhev": "М’який гібрид (MHEV)", "parallel": "Повний паралельний (HEV з АКП, DSG/DCT)",
          "series": "Повний послідовно-паралельний (HEV, e-CVT)", "phev": "Плагін-гібрид (PHEV, заряджається від розетки)",
          "erev": "З подовжувачем запасу ходу (EREV)"}
_EREV = re.compile(r"\berev\b|\breev\b|range extender|\brex\b")
_PHEV = re.compile(r"phev|plug-in|e-?hybrid\b|recharge|\bdm-?[ip]\b|\b\d{3}x?e\b|кВт·год")
_MHEV = re.compile(r"mhev|mild|eassist|\b48 ?v\b|shvs|micro hybrid|boosterjet")
_SPLIT = re.compile(r"e-?cvt|\bcvt\b|\bdht\b|e:hev|i-mmd|e-power|редуктор|multimode|мультирежим|voltec")


def hybrid_type(c: dict[str, Any]) -> str | None:
    if c.get("fuel") != "hybrid":
        return None
    n = f"{c.get('name') or ''} {c.get('transmission') or ''}".lower()
    if _EREV.search(n):
        return "erev"
    if _PHEV.search(n) or (c.get("battery") or 0) >= 5:
        return "phev"
    # Japanese kei cars (660 cm³) sold as "Hybrid" carry a small starter-generator
    if _MHEV.search(n) or (c.get("displacement") or 9999) <= 700:
        return "mhev"
    return "series" if _SPLIT.search(n) else "parallel"


def load_cars(db: Session) -> list[Car]:
    stmt = (
        select(Modification)
        .options(
            joinedload(Modification.generation).joinedload(Generation.model).joinedload(CarModel.brand),
            selectinload(Modification.issues),
        )
        .order_by(Modification.slug)
    )
    cars = [to_dict(m) for m in db.scalars(stmt).unique()]
    # primary photo per modification, with its attribution
    from .photos import LICENSES  # local import: photos imports settings only, avoids a cycle at startup
    prim = {p.modification_id: p for p in db.scalars(select(CarPhoto).where(CarPhoto.is_primary.is_(True)))}
    ids = {m_id: slug for m_id, slug in db.execute(select(Modification.id, Modification.slug))}
    by_slug = {ids[k]: v for k, v in prim.items() if k in ids}
    for c in cars:
        p = by_slug.get(c["slug"])
        c["photo"] = {"url": f"/api/media/photos/{p.filename}", "width": p.width, "height": p.height, "author": p.author,
                      "license": LICENSES.get(p.license, p.license), "source_url": p.source_url} if p else None
    logos, dark = brand_logos(), brand_logos("logos-dark.json")
    for c in cars:
        c["brand_logo"] = f"/api/art/logos/{logos[c['brand']]}" if c["brand"] in logos else None
        c["brand_logo_dark"] = f"/api/art/logos/{dark[c['brand']]}" if c["brand"] in dark else None
    attach_car_art(cars)
    # yearly maintenance and repairs estimated by class where the catalogue has no data (see estimates.py)
    estimate_running_costs(cars)
    estimate_weights(cars)  # curb weight from the same generation, model or body size where it is missing
    mark_ncap_sources(cars)  # the euroncap.com page (or dataset) behind each rating; the rest is reference only
    attach_nhtsa(cars)  # owners' complaints and recalls in the US for the generation
    hide = not get_settings().show_prices
    for c in cars:
        c.setdefault("estimated", [])
        c["hybrid_type"] = hybrid_type(c)
        if hide:
            c["price"] = None  # new-car list price; see Settings.show_prices
    return cars


OWNERS_MIN = 3  # owners' reliability ratings needed before they count


def blend_owner_reliability(db: Session, cars: list[Car]) -> list[Car]:
    """Mixes owners' 1–5 reliability ratings from published reviews into the expert index.

    The owners' share grows with their number, up to half at 10 ratings; the expert value stays in
    reliability_expert. With 5 or more owners the confidence is at least medium, with 15 or more high.
    """
    rows = db.execute(select(Modification.slug, func.count(Review.reliability), func.avg(Review.reliability))
                      .join(Review, Review.modification_id == Modification.id)
                      .where(Review.status == "published", Review.reliability.is_not(None))
                      .group_by(Modification.slug)).all()
    stats = {slug: (n, float(avg)) for slug, n, avg in rows if n >= OWNERS_MIN}
    for c in cars:
        st = stats.get(c["slug"])
        if not st:
            continue
        n, avg = st
        owner = (avg - 1) / 4 * 100
        expert = c.get("reliability")
        c["reliability_expert"] = expert
        c["reliability_confidence_expert"] = c.get("reliability_confidence")
        c["owners_reliability"] = {"count": n, "average": round(avg, 1)}
        if expert is None:
            c["reliability"] = round(owner)
        else:
            w = min(0.5, n / 20)
            c["reliability"] = round(expert * (1 - w) + owner * w)
        rank = {"низька": 0, "середня": 1, "висока": 2}
        need = 2 if n >= 15 else 1 if n >= 5 else 0
        if rank.get(c.get("reliability_confidence") or "низька", 0) < need:
            c["reliability_confidence"] = ("низька", "середня", "висока")[need]
    return cars


def with_scores(cars: list[Car], env: Env) -> list[Car]:
    scores = compute_scores(cars, env)
    for c in cars:
        c["scores"] = scores[c["slug"]]
        c["cost_per_100km"] = cost_per_100km(c, env)
        c["range_km"] = real_range_km(c)
        t = tco(c, Env(env.petrol, env.diesel, env.kwh, env.rate, 15000, 5, env.other, env.h2))
        c["tco_5y"] = t.total if t else None
        c["running_per_year"] = running_per_year(c, env)
    return cars


def unit(c: Car) -> str:
    return {"electric": "кВт·год/100 км", "hydrogen": "кг/100 км"}.get(c["fuel"], "л/100 км")


def _est(c: Car, field: str) -> str | None:
    """«≈ 450 (оцінка за класом)» for estimated running costs, the plain number otherwise."""
    v = c.get(field)
    if v is None:
        return None
    if field not in c.get("estimated", []):
        return fmt_num(v, 0)
    return f"≈ {fmt_num(v, 0)} (оцінка {c['weight_basis']})" if field == "weight" else f"≈ {fmt_num(v, 0)} (оцінка за класом)"


Row = tuple[str, Callable[[Car], Any], dict[str, Any]]
ROWS: list[tuple[str, list[Row]]] = [
    ("Ідентифікація", [
        ("Марка", lambda c: c["brand"], {}), ("Модель", lambda c: c["model"], {}),
        ("Покоління", lambda c: c["generation"], {}),
        ("Роки випуску", lambda c: span(c["year_from"], c["year_to"], c.get("in_production", False)), {}),
        ("Рік, для якого ціна", lambda c: c.get("for_year") or c.get("year_ref"), {}),
        ("Кузов", lambda c: BODY.get(c["body"]), {}),
    ]),
    ("Двигун і трансмісія", [
        ("Код двигуна", lambda c: c["engine_code"], {}), ("Паливо", lambda c: FUEL.get(c["fuel"]), {}),
        ("Об’єм, см³", lambda c: c["displacement"], {"num": 0}),
        ("Потужність, к.с.", lambda c: c["hp"], {"num": 0, "best": "max"}),
        ("Момент, Н·м", lambda c: c["torque"], {"num": 0, "best": "max"}),
        ("КПП", lambda c: c["transmission"], {}), ("Привід", lambda c: DRIVE.get(c["drive"]), {}),
    ]),
    ("Динаміка", [
        ("0–100 км/год, с", lambda c: c["acc"], {"num": 1, "best": "min"}),
        ("Макс. швидкість, км/год", lambda c: c["vmax"], {"num": 0, "best": "max"}),
    ]),
    ("Економічність", [
        ("Витрата (паспорт)", lambda c: c["cons_pass"], {"num": 1, "best": "min", "unit": unit}),
        ("Витрата (реальна)", lambda c: c["cons_real"], {"num": 1, "best": "min", "unit": unit}),
        ("Вартість 100 км, $", lambda c: c.get("cost_per_100km"), {"num": 2, "best": "min"}),
        ("Запас ходу (реальний), км", lambda c: c.get("range_km"), {"num": 0, "best": "max"}),
    ]),
    ("Габарити", [
        ("Довжина, мм", lambda c: c["length"], {"num": 0}),
        ("Колісна база, мм", lambda c: c["wheelbase"], {"num": 0, "best": "max"}),
        ("Кліренс, мм", lambda c: c["clearance"], {"num": 0, "best": "max"}),
        ("Багажник, л", lambda c: c["trunk"], {"num": 0, "best": "max"}),
        ("Споряджена маса, кг", lambda c: _est(c, "weight"), {}),
        ("Маса на 1 к.с., кг", lambda c: round(c["weight"] / c["hp"], 1) if c.get("weight") and c.get("hp") and "weight" not in c["estimated"] else None,
         {"num": 1, "best": "min"}),
    ]),
    ("Безпека і комфорт", [
        ("Euro NCAP, зірок", lambda c: c["ncap"],
         {"num": 0, "best": "max", "fmt": lambda c: (f"{c['ncap']} ({c['ncap_year']}"
                                                    + (", довідково)" if c.get("ncap_reference") else ")"))
                                                   if c["ncap"] is not None else None}),
        ("Подушки безпеки", lambda c: c["airbags"], {"num": 0, "best": "max"}),
        ("Асистенти", lambda c: len(c["assists"]) or None,
         {"num": 0, "best": "max", "fmt": lambda c: ", ".join(ASSIST.get(a, a) for a in c["assists"]) or None}),
        ("Індекс комфорту (0–10)", lambda c: c["comfort"], {"num": 1, "best": "max"}),
    ]),
    ("Експлуатація", [
        ("Надійність (0–100)", lambda c: c["reliability"],
         {"num": 0, "best": "max", "fmt": lambda c: f"{c['reliability']} · упевненість {c['reliability_confidence']}" if c["reliability"] is not None else None}),
        ("ТО на рік, $", lambda c: c["maint_per_year"], {"num": 0, "best": "min", "fmt": lambda c: _est(c, "maint_per_year")}),
        ("Ремонти на рік (оцінка), $", lambda c: c["repair_per_year"], {"num": 0, "best": "min", "fmt": lambda c: _est(c, "repair_per_year")}),
        ("Утримання на рік (15 000 км), $", lambda c: c.get("running_per_year"), {"num": 0, "best": "min"}),
        ("Типові несправності", lambda c: "; ".join(i["part"] for i in c["issues"]) or None, {}),
    ]),
    ("Ринок", [
        ("Ціна, $", lambda c: c["price"], {"num": 0, "best": "min"}),
        ("Знецінення на рік, %", lambda c: c["depreciation"] * 100 if c["depreciation"] is not None else None, {"num": 1, "best": "min"}),
        ("Ліквідність", lambda c: c["liquidity"], {}),
        ("Володіння 5 років, $", lambda c: c.get("tco_5y"), {"num": 0, "best": "min"}),
    ]),
]


def fmt_num(v: float, digits: int) -> str:
    return f"{v:,.{digits}f}".replace(",", " ").replace(".", ",")


# Rows that only make sense with catalogue prices (see Settings.show_prices).
PRICE_ROWS = {"Рік, для якого ціна", "Ціна, $", "Володіння 5 років, $"}


# Rows whose best value is a list (a count behind it), so "+2" would say little.
NO_LEAD_ROWS = {"Асистенти"}

HINT_ROWS = {"Марка": "brand", "Модель": "model", "Покоління": "generation", "Кузов": "body", "Код двигуна": "engine", "Паливо": "engine", "КПП": "transmission", "Привід": "drive"}


def comparison_table(cars: list[Car], hint_ctx: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Rows with display values and the indexes of the best value.
    Best is only marked when all cars share the same unit and values differ."""
    groups = []
    hide = not get_settings().show_prices
    for group, rows in ROWS:
        out_rows = []
        for label, fn, o in rows:
            if hide and label in PRICE_ROWS:
                continue
            raw = [fn(c) for c in cars]
            display: list[str | None] = []
            for c, r in zip(cars, raw):
                if "fmt" in o:
                    display.append(o["fmt"](c))
                elif r is None:
                    display.append(None)
                elif "num" in o:
                    display.append(fmt_num(r, o["num"]) + (" " + o["unit"](c) if "unit" in o else ""))
                else:
                    display.append(str(r))
            best: list[int] = []
            if o.get("best"):
                units = {o["unit"](c) if "unit" in o else "" for c in cars}
                vals = [r for r in raw if r is not None]
                if len(units) == 1 and len(vals) > 1 and len(set(vals)) > 1:
                    target = max(vals) if o["best"] == "max" else min(vals)
                    best = [i for i, r in enumerate(raw) if r == target]
            row = {"label": label, "values": display, "best": best, "same": len({str(d) for d in display}) == 1}
            # how far the best value is ahead of the next one ("+9", "−1,5"); not for lists such as the assists
            if best and label not in NO_LEAD_ROWS:
                rest = [r for r in raw if r is not None and r != target]
                nxt = max(rest) if o["best"] == "max" else min(rest)
                row["lead"] = ("+" if o["best"] == "max" else "−") + fmt_num(abs(target - nxt), o.get("num", 0))
            if label in HINT_ROWS:  # plain-language hint behind the value (see services/explain.py)
                row["hints"] = [explain_all_ctx(c, hint_ctx).get(HINT_ROWS[label]) for c in cars]
            out_rows.append(row)
        groups.append({"group": group, "rows": out_rows})
    return groups
