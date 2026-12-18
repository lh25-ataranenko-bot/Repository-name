"""Buying a car at a US insurance auction (Copart, IAAI): what it costs in Ukraine and how much to bid.

total in Ukraine = bid + auction fees + delivery to the Ukrainian border + customs + broker, certification and registration
market value     = what the same car in good condition costs in Ukraine (catalogue price for its year and mileage)
recommended bid  = the highest bid at which the total stays below the market value minus the chosen margin (repairs extra)
likely result    = the usual range of winning bids for this damage, as a share of the car's clean US value

Auction fees follow the published tiered buyer-fee tables (they change every year: the page shows them and lets you
type your own). Every figure is an estimate: the lot page and your broker have the final word.
"""

from dataclasses import dataclass
from typing import Any

from . import customs, delivery

# Buyer fee for a vehicle without a clean title (secured payment), by the sale price: (up to, fee); above the last row — % of price.
BUYER_FEE: dict[str, list[tuple[float, float]]] = {
    "copart": [(49.99, 25), (99.99, 45), (199.99, 80), (299.99, 130), (349.99, 137.5), (399.99, 145), (449.99, 175), (499.99, 185),
               (549.99, 205), (599.99, 210), (699.99, 240), (799.99, 270), (899.99, 295), (999.99, 320), (1199.99, 375),
               (1299.99, 395), (1399.99, 410), (1499.99, 430), (1599.99, 445), (1699.99, 465), (1799.99, 485), (1999.99, 510),
               (2399.99, 535), (2499.99, 570), (2999.99, 610), (3499.99, 655), (3999.99, 705), (4499.99, 725), (4999.99, 750),
               (5499.99, 775), (5999.99, 800), (6499.99, 825), (6999.99, 845), (7499.99, 880), (7999.99, 900), (8499.99, 925),
               (9999.99, 945), (14999.99, 1000)],
    "iaai": [(49.99, 25), (99.99, 45), (199.99, 80), (299.99, 120), (399.99, 150), (499.99, 175), (599.99, 200), (699.99, 230),
             (799.99, 260), (899.99, 285), (999.99, 310), (1199.99, 360), (1499.99, 420), (1999.99, 500), (2499.99, 560),
             (2999.99, 600), (3499.99, 650), (3999.99, 700), (4999.99, 750), (5999.99, 800), (6999.99, 850), (7999.99, 900),
             (9999.99, 950), (14999.99, 1050)],
}
PERCENT_ABOVE = {"copart": 7.5, "iaai": 7.5}  # % of the price above the last row
# Online bidding fee by price: (up to, fee).
VIRTUAL_FEE = [(99.99, 0), (499.99, 50), (999.99, 65), (1499.99, 85), (1999.99, 95), (3999.99, 110), (5999.99, 125),
               (7999.99, 145), (float("inf"), 160)]
FIXED_FEES = {"copart": [("Gate fee (вивезення з майданчика)", 95), ("Environmental fee", 15)],
              "iaai": [("Service fee (оформлення)", 95), ("Environmental fee", 15)]}
AUCTION_LABEL = {"copart": "Copart", "iaai": "IAAI"}

# Usual winning bids as a share of the clean US retail value, by the primary damage.
DAMAGE: dict[str, tuple[str, float, float]] = {
    "none": ("Без пошкоджень / дрібні подряпини", 0.55, 0.75),
    "minor": ("Незначні вм'ятини, подряпини", 0.45, 0.65),
    "hail": ("Град", 0.40, 0.60),
    "rear": ("Задня частина", 0.35, 0.55),
    "side": ("Бік", 0.30, 0.50),
    "front": ("Передня частина", 0.25, 0.45),
    "mechanical": ("Механічні несправності", 0.25, 0.45),
    "rollover": ("Перекидання", 0.12, 0.25),
    "flood": ("Затоплення", 0.12, 0.28),
    "fire": ("Пожежа", 0.05, 0.15),
}
# Most US cars on the Ukrainian market came in damaged and were repaired, so their prices sit well below what a clean car
# would cost to import: the clean US value is this much above the "import parity" price (checked against typical lots).
US_VALUE_K = 1.4
# US state of the auction yard → region of the delivery tables.
STATE_REGION = {
    **{s: "northeast" for s in "CT DE MA MD ME NH NJ NY PA RI VT VA DC WV".split()},
    **{s: "southeast" for s in "AL FL GA NC SC TN MS KY".split()},
    **{s: "midwest" for s in "IL IN IA KS MI MN MO NE ND OH SD WI".split()},
    **{s: "texas" for s in "TX OK LA AR NM".split()},
    **{s: "west" for s in "AZ CA CO ID MT NV OR UT WA WY AK HI".split()},
}


@dataclass
class Extras:
    broker: float = 400  # broker or dealer fee for buying on the auction for you
    certification: float = 250  # certification (homologation) in Ukraine
    registration: float = 150  # registration and number plates
    margin_pct: float = 10  # how much cheaper than the market the total should be


def buyer_fee(auction: str, price: float) -> float:
    for top, fee in BUYER_FEE[auction]:
        if price <= top:
            return fee
    return round(price * PERCENT_ABOVE[auction] / 100, 2)


def virtual_fee(price: float) -> float:
    return next(fee for top, fee in VIRTUAL_FEE if price <= top)


def fees(auction: str, price: float) -> list[tuple[str, float]]:
    return [("Збір покупця (buyer fee)", buyer_fee(auction, price)), ("Збір за онлайн-торги", virtual_fee(price)),
            *FIXED_FEES[auction]]


def landed(*, auction: str, bid: float, car: dict[str, Any], year: int, region: str, port: str, usd_uah: float, eur_uah: float,
           current_year: int, extras: Extras, fees_override: float | None = None, delivery_override: float | None = None,
           customs_rates: customs.CustomsRates | None = None) -> dict[str, Any]:
    """Every cost from the winning bid to a registered car in Ukraine, without repairs; amounts in USD."""
    fee_lines = fees(auction, bid)
    fee_total = fees_override if fees_override is not None else sum(v for _, v in fee_lines)
    dl = delivery.calculate(origin="us", body=car.get("body") or "sedan", fuel=car.get("fuel") or "petrol", region=region,
                            port=port, usd_uah=usd_uah, eur_uah=eur_uah)
    del_usd = delivery_override if delivery_override is not None else dl["total"]["usd"]
    fuel = car.get("fuel") or "petrol"
    cu = customs.calculate(price=bid + fee_total, currency="USD", delivery=del_usd, production_year=year, fuel=fuel,
                           cc=car.get("displacement") if fuel in ("petrol", "diesel") else None,
                           battery_kwh=car.get("battery") if fuel == "electric" else None, eu_origin=False,
                           eur_uah=eur_uah, usd_uah=usd_uah, current_year=current_year, rates=customs_rates)
    customs_usd = (cu["customs_total"]["uah"] + next(x["uah"] for x in cu["lines"] if x["key"] == "pension")) / usd_uah
    other = extras.broker + extras.certification + extras.registration
    total = bid + fee_total + del_usd + customs_usd + other
    return {"bid": bid, "fees": fee_total, "fee_lines": [{"label": l, "usd": v} for l, v in fee_lines], "delivery": del_usd,
            "delivery_lines": dl["lines"], "delivery_days": dl["days"], "customs": customs_usd, "customs_lines": cu["lines"],
            "other": other, "total": total}


def _solve(f: Any, target: float, hi: float = 400_000) -> float:
    """The largest x in [0, hi] with f(x) <= target (f grows with x); 0 when even f(0) is above it."""
    lo = 0.0
    if f(lo) > target:
        return 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) <= target else (lo, mid)
    return lo


def estimate(*, auction: str, car: dict[str, Any], year: int, market_value: float | None, region: str, port: str,
             damage: str, run_drive: bool, clean_title: bool, retail_value: float | None, bid: float | None,
             usd_uah: float, eur_uah: float, current_year: int, extras: Extras, fees_override: float | None = None,
             delivery_override: float | None = None) -> dict[str, Any]:
    common = dict(auction=auction, car=car, year=year, region=region, port=port, usd_uah=usd_uah, eur_uah=eur_uah,
                  current_year=current_year, extras=extras, fees_override=fees_override, delivery_override=delivery_override)

    def total(b: float) -> float:
        return landed(bid=b, **common)["total"]

    notes: list[str] = []
    # Clean US value: from the lot page if given, otherwise the price at which an undamaged import would just match the
    # Ukrainian market (no auction fees, broker or margin): a rough guide when the lot does not show one.
    us_value = retail_value
    if not us_value and market_value:
        plain = Extras(0, extras.certification, extras.registration, 0)
        parity = _solve(lambda x: landed(bid=x, **{**common, "extras": plain, "fees_override": 0})["total"], market_value)
        us_value = min(parity * US_VALUE_K, market_value * 0.95)
        notes.append("Ціну цього авто в США без пошкоджень оцінено з української ринкової ціни. Якщо на сторінці лоту є "
                     "«Est. Retail Value» або «ACV», впишіть її — діапазон ставок стане точнішим.")
    if not us_value:
        notes.append("Не вдалося оцінити ціну авто в США: впишіть «Est. Retail Value» або «ACV» з картки лоту, щоб побачити діапазон ставок.")
    label, lo_k, hi_k = DAMAGE.get(damage, DAMAGE["front"])
    k = (1.0 if run_drive else 0.85) * (1.12 if clean_title else 1.0)
    win = None
    if us_value:
        lo, hi = us_value * min(0.85, lo_k * k), us_value * min(0.9, hi_k * k)
        win = {"low": round(lo, -1), "high": round(hi, -1), "us_value": round(us_value, -1), "damage": label,
               "total_low": total(lo), "total_high": total(hi)}
    rec = None
    if market_value:
        target = market_value * (1 - extras.margin_pct / 100)
        rb = _solve(total, target)
        rec = {"bid": round(rb, -1) if rb > 0 else 0, "target_total": target, "total": total(rb) if rb > 0 else None}
        if rb <= 0:
            notes.append("Навіть за мінімальної ставки авто разом із доставкою та розмитненням не виходить дешевшим за "
                         "ринок з урахуванням вашого запасу: таку покупку краще не розглядати.")
    current = landed(bid=bid, **common) if bid else None
    verdict = None
    if current and rec:
        # amounts in USD; the page formats them in the chosen currency
        if rec["bid"] <= 0 or bid > rec["bid"]:
            verdict = {"tone": "bad", "kind": "over", "amount": current["total"]}
        else:
            verdict = {"tone": "good", "kind": "room", "amount": rec["bid"] - bid}
    if damage != "none":
        notes.append("Ремонт не враховано: оцініть його за фото лоту або з майстром і відніміть від рекомендованої ставки.")
    return {"auction": AUCTION_LABEL[auction], "market_value": market_value, "winning": win, "recommended": rec,
            "current": current, "verdict": verdict, "notes": notes,
            "example": landed(bid=rec["bid"], **common) if rec and rec["bid"] > 0 else (landed(bid=win["low"], **common) if win else None)}


def lot_links(auction: str, lot: str | None, vin: str | None) -> list[dict[str, str]]:
    out = []
    if lot:
        out.append({"label": f"Лот {lot} на {AUCTION_LABEL[auction]}",
                    "url": f"https://www.copart.com/lot/{lot}" if auction == "copart" else f"https://www.iaai.com/Search?Keyword={lot}"})
    if vin:
        out.append({"label": "Пошук VIN на Copart", "url": f"https://www.copart.com/lotSearchResults?free=true&query={vin}"})
        out.append({"label": "Пошук VIN на IAAI", "url": f"https://www.iaai.com/Search?Keyword={vin}"})
    return out
