"""Cost formulas from the product spec.

TCO = P + F + M + R + I + O + C − S   (C — loan interest paid while owning the car)
F   = (D × C / 100) × Q
S   = P × Π (1 − d × k(age))        over the years owned; k: cars lose value faster when young
R   = Σ repair × g(age) × m(km)     repairs grow as the car ages and with mileage
M   = maint × m(km)                 service intervals follow the distance driven
I   = ОСЦПВ (+ КАСКО: kasko_pct of P, required for a car bought on credit)

Without the car's age (catalogue scoring) k = g = 1: the catalogue's average yearly figures.

All money is USD; fuel and electricity prices come in UAH and are converted with `rate`.
Every function takes plain dicts so the formulas can be tested without a database.
"""

from dataclasses import asdict, dataclass, field
from typing import Any

from ..config import get_settings

Car = dict[str, Any]


@dataclass
class Env:
    petrol: float
    diesel: float
    kwh: float
    rate: float
    km: int
    years: int
    other: float
    h2: float = field(default_factory=lambda: get_settings().h2_uah)  # UAH per kg of hydrogen
    kasko: bool = False  # full cover on top of the compulsory ОСЦПВ

    @classmethod
    def default(cls) -> "Env":
        s = get_settings()
        from .fuel import prices  # АЗС24 averages once fetched, the configured ones before that
        from .fx import rates  # official NBU rate once fetched, the configured one before that
        f = prices()
        return cls(f["petrol"], f["diesel"], s.kwh_uah, rates()["usd_uah"], s.km_per_year, 5, s.other_per_year)


@dataclass
class Overrides:
    price: float | None = None
    cons: float | None = None
    maint: float | None = None
    repair: float | None = None
    ins: float | None = None
    dep_pct: float | None = None  # % per year


@dataclass
class Credit:
    down_payment_pct: float = 30.0
    rate_pct: float = 18.0  # annual
    term_months: int = 60


def loan(principal: float, c: Credit, months_owned: int) -> dict[str, float]:
    """Annuity loan. Interest counts only for the months the car is owned; selling it repays the rest."""
    r = c.rate_pct / 100 / 12
    n = c.term_months
    payment = principal / n if r == 0 else principal * r / (1 - (1 + r) ** -n)
    balance, interest_owned = principal, 0.0
    for _ in range(min(n, months_owned)):
        interest = balance * r
        interest_owned += interest
        balance -= payment - interest
    return {"principal": principal, "monthly_payment": payment, "interest_total": payment * n - principal,
            "interest_in_period": interest_owned, "balance_at_sale": max(0.0, balance)}


@dataclass
class TcoResult:
    P: float
    F: float
    M: float
    R: float
    I: float  # noqa: E741 — name from the spec
    O: float  # noqa: E741
    S: float
    depreciation: float
    total: float
    per_month: float
    per_km: float
    years: int
    km_per_year: int
    assumptions: dict[str, Any] = field(default_factory=dict)
    C: float = 0.0
    credit: dict[str, float] | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def is_ev(car: Car) -> bool:
    return car.get("fuel") == "electric"


def consumption(car: Car) -> tuple[float, bool] | None:
    """Real consumption when known, otherwise passport, with a flag saying which one."""
    if car.get("cons_real") is not None:
        return car["cons_real"], True
    if car.get("cons_pass") is not None:
        return car["cons_pass"], False
    return None


def energy_price_uah(car: Car, env: Env) -> float:
    if car.get("fuel") == "diesel":
        return env.diesel
    if car.get("fuel") == "electric":
        return env.kwh
    if car.get("fuel") == "hydrogen":
        return env.h2
    return env.petrol


def cost_per_100km(car: Car, env: Env) -> float | None:
    c = consumption(car)
    return None if c is None else c[0] * energy_price_uah(car, env) / env.rate


def real_range_km(car: Car) -> float | None:
    """Range on a full tank or charge: tank (l) or battery (kWh) × 100 ÷ consumption per 100 km.
    Plug-in hybrids count fuel only, and only with a real-world figure: their official one includes
    the battery and would promise thousands of kilometres."""
    cap = car.get("battery") if is_ev(car) else car.get("tank")
    if not is_ev(car) and car.get("hybrid_type") in ("phev", "erev"):
        real = car.get("cons_real")
        return cap * 100 / real if cap and real and real >= 3 else None
    c = consumption(car)
    return None if c is None or not cap else cap * 100 / c[0]


def running_per_year(car: Car, env: Env, km: int = 15000) -> float | None:
    """Yearly cost of keeping the car on the road without the items that depend on its price
    (depreciation, full cover): energy, maintenance, repairs, compulsory insurance and other costs."""
    c = consumption(car)
    if c is None or car.get("maint_per_year") is None or car.get("repair_per_year") is None:
        return None
    return (km * c[0] / 100 * energy_price_uah(car, env) / env.rate + car["maint_per_year"] + car["repair_per_year"]
            + osago_usd(car, env.rate) + env.other)


def osago_usd(car: Car, rate: float) -> float:
    """Compulsory liability insurance a year: the base rate times the engine-size factor of the tariff."""
    cc = car.get("displacement") or 0
    k = 1.0 if is_ev(car) or cc <= 1600 else 1.14 if cc <= 2000 else 1.18 if cc <= 3000 else 1.82
    return get_settings().osago_uah * k / rate


def insurance_usd(car: Car, price: float | None, rate: float, kasko: bool) -> float | None:
    """ОСЦПВ, plus КАСКО as a share of the price when chosen. None when КАСКО is asked for without a price."""
    if kasko and price is None:
        return None
    return round(osago_usd(car, rate) + (price * get_settings().kasko_pct / 100 if kasko else 0))


# Depreciation by age relative to the catalogue's average yearly rate: steep in the first years, slow for old cars.
# The first five values average 1, so a new car loses what the catalogue rate says over five years.
DEP_BY_AGE = (1.25, 1.05, 0.95, 0.9, 0.85, 0.75, 0.75, 0.75, 0.6, 0.6, 0.6, 0.6)
DEP_OLD = 0.45  # 12 years and older


def dep_factor(age: int) -> float:
    return DEP_BY_AGE[age] if age < len(DEP_BY_AGE) else DEP_OLD


def repair_factor(age: int) -> float:
    """Repairs relative to the catalogue average (a car of about five years): little under warranty, up to double when old."""
    return min(2.0, max(0.4, 0.4 + 0.12 * age))


def km_factor(km: int, low: float) -> float:
    """Service and wear follow the distance: 15 000 km a year is the catalogue basis."""
    return min(2.5, max(low, km / 15000))


def default_inputs(car: Car, rate: float | None = None, kasko: bool = False) -> dict[str, float | None]:
    price = car.get("price")
    cons = consumption(car)
    return {
        "price": price,
        "cons": cons[0] if cons else None,
        "maint": car.get("maint_per_year"),
        "repair": car.get("repair_per_year"),
        "ins": insurance_usd(car, price, rate or Env.default().rate, kasko),
        "dep_pct": round(car["depreciation"] * 100, 1) if car.get("depreciation") is not None else None,
    }


def tco(car: Car, env: Env, ov: Overrides | None = None, credit: Credit | None = None,
        age: int | None = None, repair_mult: float = 1.0) -> TcoResult | None:
    """Returns None when an input is missing: we never invent a value.

    age — the car's age in years at purchase. With it depreciation, repairs and service follow the age and the
    mileage; figures the user typed (repairs, maintenance, depreciation) are taken as they are.
    repair_mult scales repairs for what-if scenarios.
    """
    kasko = env.kasko or credit is not None  # a bank lends only on a car with full cover
    d = default_inputs(car, env.rate, kasko)
    typed = {k: v for k, v in asdict(ov).items() if v is not None} if ov else {}
    d.update(typed)
    if "ins" not in typed and "price" in typed:  # the price was entered by the user
        d["ins"] = insurance_usd(car, d["price"], env.rate, kasko)
    if any(d[k] is None for k in ("price", "cons", "maint", "repair", "ins", "dep_pct")):
        return None
    years, km = env.years, env.km
    distance = km * years
    q = energy_price_uah(car, env) / env.rate
    P = float(d["price"])
    F = distance * d["cons"] / 100 * q
    aged = age is not None
    a0 = max(0, age or 0)
    M = d["maint"] * years * (km_factor(km, 0.6) if aged and "maint" not in typed else 1)
    if aged and "repair" not in typed:
        R = sum(d["repair"] * repair_factor(a0 + i) for i in range(years)) * km_factor(km, 0.5)
    else:
        R = d["repair"] * years
    R *= repair_mult
    I = d["ins"] * years  # noqa: E741
    O = env.other * years  # noqa: E741
    rate = d["dep_pct"] / 100
    if aged and "dep_pct" not in typed:
        S = P
        for i in range(years):
            S *= 1 - min(0.5, rate * dep_factor(a0 + i))
    else:
        S = P * (1 - rate) ** years
    ln = loan(P * (1 - credit.down_payment_pct / 100), credit, years * 12) if credit else None
    C = ln["interest_in_period"] if ln else 0.0
    total = P + F + M + R + I + O + C - S
    return TcoResult(
        P=P, F=F, M=M, R=R, I=I, O=O, S=S, depreciation=P - S, total=total, C=C, credit=ln,
        per_month=total / (years * 12), per_km=total / distance if distance else 0,
        years=years, km_per_year=km,
        assumptions={**d, "fuel_price_uah": energy_price_uah(car, env), "rate": env.rate, "age": age if aged else None,
                     "kasko": kasko, "osago": round(osago_usd(car, env.rate)),
                     "consumption_is_real": bool(consumption(car) and consumption(car)[1]) and (ov is None or ov.cons is None)},
    )


def price_for_year(car: Car, year: int | None) -> float | None:
    """Market price of a car of the given production year, from the reference price and yearly depreciation.

    price(year) = price × (1 − d) ^ (year_ref − year). None outside the production years or without data.
    """
    if year is None:
        return car.get("price")
    if car.get("price") is None or car.get("depreciation") is None or not car.get("year_ref"):
        return None
    if car.get("year_from") and not car["year_from"] <= year <= (car.get("year_to") or year):
        return None
    return round(car["price"] * (1 - car["depreciation"]) ** (car["year_ref"] - year), -1)
