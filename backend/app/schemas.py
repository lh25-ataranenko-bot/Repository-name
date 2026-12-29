from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator

from .services.calc import Env, Overrides
from .years import Year


class EnvIn(BaseModel):
    petrol: float | None = Field(None, ge=0, le=1000)
    diesel: float | None = Field(None, ge=0, le=1000)
    kwh: float | None = Field(None, ge=0, le=100)
    h2: float | None = Field(None, ge=0, le=10000)
    rate: float | None = Field(None, gt=0, le=1000)
    km: int | None = Field(None, ge=0, le=200000)
    years: int | None = Field(None, ge=1, le=20)
    other: float | None = Field(None, ge=0, le=100000)
    kasko: bool | None = None  # full cover on top of the compulsory ОСЦПВ

    def to_env(self) -> Env:
        env = Env.default()
        for k, v in self.model_dump(exclude_none=True).items():
            setattr(env, k, v)
        return env


class OverridesIn(BaseModel):
    price: float | None = Field(None, ge=0)
    cons: float | None = Field(None, ge=0, le=100)
    maint: float | None = Field(None, ge=0)
    repair: float | None = Field(None, ge=0)
    ins: float | None = Field(None, ge=0)
    dep_pct: float | None = Field(None, ge=0, le=100)

    def to_overrides(self) -> Overrides:
        return Overrides(**self.model_dump())


class CompareIn(BaseModel):
    slugs: list[str] = Field(min_length=2, max_length=5)
    env: EnvIn = EnvIn()
    # Production year per car: price, resale and insurance are then counted from a car of that year.
    years: dict[str, Year] = Field({}, max_length=5)


class CreditIn(BaseModel):
    down_payment_pct: float = Field(30, ge=0, le=95)
    rate_pct: float = Field(18, ge=0, le=100)
    term_months: int = Field(60, ge=6, le=120)


class TcoIn(BaseModel):
    credit: CreditIn | None = None
    slugs: list[str] = Field(min_length=1, max_length=5)
    env: EnvIn = EnvIn()
    overrides: dict[str, OverridesIn] = {}
    # Production year per car: price, resale and insurance are then counted from a car of that year.
    years: dict[str, Year] = Field({}, max_length=5)


class Filters(BaseModel):
    max_price: float | None = Field(None, ge=0)
    year: Year | None = None
    brand: str | None = Field(None, max_length=80)
    model: str | None = Field(None, max_length=80)
    body: str | None = None
    fuel: str | None = None
    trans: Literal["any", "automatic", "manual"] | None = None
    # the kind of automatic: auto (torque converter), robot (DSG/DCT), cvt, reducer (electric)
    trans_type: str | None = Field(None, max_length=20)
    hybrid_type: str | None = Field(None, max_length=20)  # mhev, parallel, series, phev, erev
    year_from: Year | None = None
    year_to: Year | None = None
    min_clearance: int | None = Field(None, ge=0, le=500)  # mm; "Бездоріжжя" asks for 180+
    # «Розширений пошук»
    hp_from: int | None = Field(None, ge=0, le=3000)
    hp_to: int | None = Field(None, ge=0, le=3000)
    disp_from: float | None = Field(None, ge=0, le=10)  # litres
    disp_to: float | None = Field(None, ge=0, le=10)
    max_cons: float | None = Field(None, ge=0, le=100)
    range_from: int | None = Field(None, ge=0, le=3000)  # km on a full tank / charge (worked out)
    acc_to: float | None = Field(None, ge=0, le=60)  # 0–100 km/h, s
    trunk_from: int | None = Field(None, ge=0, le=5000)  # litres
    length_to: int | None = Field(None, ge=0, le=8000)  # mm
    torque_from: int | None = Field(None, ge=0, le=3000)  # N·m
    ncap_from: int | None = Field(None, ge=1, le=5)  # Euro NCAP stars
    drive: str | None = None
    in_production: bool = False
    market: Literal["all", "eu", "us"] = "all"


class RatingIn(BaseModel):
    limit: int = Field(50, ge=1, le=200)
    weights: dict[str, float] = {}
    preset: str | None = None
    filters: Filters = Filters()
    env: EnvIn = EnvIn()


class ParseIn(BaseModel):
    q: str = Field(max_length=500)


class CheckIn(BaseModel):
    slug: str
    year: Year
    km: int = Field(ge=0, le=2_000_000)
    price: float = Field(ge=0)
    condition: Literal["excellent", "good", "needs"] = "good"
    vin: str = Field("", max_length=30)


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field("", max_length=120)


class LoginIn(BaseModel):
    email: str = Field(max_length=200)
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str
    email_verified: bool = False
    email_notifications: bool = True


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class ForgotIn(BaseModel):
    email: str = Field(max_length=200)


class ResetIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class PasswordChangeIn(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(min_length=8, max_length=128)


class ProfileIn(BaseModel):
    name: str | None = Field(None, max_length=120)
    email_notifications: bool | None = None


class TokenOut(BaseModel):
    token: str
    user: UserOut


class SavedIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slugs: list[str] = Field(min_length=2, max_length=5)


class GarageCarIn(BaseModel):
    slug: str | None = None
    name: str = Field(min_length=1, max_length=120)
    start_km: int = Field(0, ge=0, le=2_000_000)


class GarageCarPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    service_interval_km: int | None = Field(None, ge=1000, le=100000)
    service_interval_months: int | None = Field(None, ge=1, le=60)


class GarageEntryIn(BaseModel):
    date: date
    type: Literal["fuel", "service", "repair", "other"]
    cost_uah: float = Field(ge=0, le=10_000_000)
    km: int = Field(ge=0, le=2_000_000)
    note: str = Field("", max_length=500)
    client_id: str | None = Field(None, min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ImportIn(BaseModel):
    csv: str = Field(max_length=2_000_000)


Body = Literal["sedan", "liftback", "crossover", "hatch", "wagon", "minivan", "van", "pickup", "coupe", "cabrio"]
FuelT = Literal["petrol", "diesel", "hybrid", "electric", "hydrogen"]
TransT = Literal["auto", "robot", "cvt", "manual", "reducer"]
DriveT = Literal["FWD", "RWD", "AWD"]


class CarFields(BaseModel):
    """Every editable characteristic. Ranges catch unit mistakes (mpg instead of l/100 km, etc.)."""
    name: str | None = Field(None, min_length=1, max_length=120)
    year_from: Year | None = None
    year_to: Year | None = None
    year_ref: Year | None = None
    body: Body | None = None
    fuel: FuelT | None = None
    engine_code: str | None = Field(None, max_length=80)
    displacement: int | None = Field(None, ge=500, le=9000)
    hp: int | None = Field(None, ge=18, le=2500)  # from the 24 hp Fiat 126 to ~2000 hp electric hypercars
    torque: int | None = Field(None, ge=30, le=3600)
    transmission: str | None = Field(None, max_length=80)
    trans_type: TransT | None = None
    drive: DriveT | None = None
    acc: float | None = Field(None, ge=1.8, le=30)
    vmax: int | None = Field(None, ge=80, le=500)
    # l/100 km (kWh/100 km for EVs, kg/100 km for hydrogen); tank in litres (kg for hydrogen): see per_fuel_units
    cons_pass: float | None = Field(None, ge=0.3, le=40)
    cons_real: float | None = Field(None, ge=0.3, le=40)
    tank: float | None = Field(None, ge=2, le=200)
    battery: float | None = Field(None, ge=5, le=250)
    length: int | None = Field(None, ge=2000, le=7000)
    width: int | None = Field(None, ge=1200, le=2600)
    height: int | None = Field(None, ge=1000, le=2500)
    wheelbase: int | None = Field(None, ge=1500, le=4500)
    clearance: int | None = Field(None, ge=80, le=400)
    weight: int | None = Field(None, ge=400, le=6000)  # curb weight, kg
    trunk: int | None = Field(None, ge=0, le=20000)  # vans: cargo volume
    ncap: int | None = Field(None, ge=0, le=5)
    ncap_year: int | None = Field(None, ge=1997, le=2100)
    airbags: int | None = Field(None, ge=0, le=20)
    assists: list[Literal["AEB", "LKA", "ACC", "BSM", "RCTA"]] | None = None
    comfort: float | None = Field(None, ge=0, le=10)
    reliability: int | None = Field(None, ge=0, le=100)
    reliability_confidence: Literal["висока", "середня", "низька"] | None = None
    maint_per_year: float | None = Field(None, ge=0, le=20000)
    repair_per_year: float | None = Field(None, ge=0, le=20000)
    depreciation: float | None = Field(None, ge=0, le=0.6)
    liquidity: Literal["висока", "середня", "низька"] | None = None
    price: float | None = Field(None, ge=500, le=5_000_000)
    source: str | None = Field(None, max_length=200)

    @model_validator(mode="after")
    def per_fuel_units(self):
        for msg in fuel_unit_errors(self.fuel, self.cons_pass, self.cons_real, self.tank):
            raise ValueError(msg)
        return self


def fuel_unit_errors(fuel: str | None, cons_pass: float | None, cons_real: float | None, tank: float | None) -> list[str]:
    """Hydrogen is measured in kilograms (about 1 kg/100 km, a 5-6 kg tank), everything else in litres or kWh."""
    if fuel is None:
        return []
    cons = [v for v in (cons_pass, cons_real) if v is not None]
    if fuel == "hydrogen":
        if any(v > 3 for v in cons):
            return ["Витрата водню вказується в кг/100 км (зазвичай близько 1)"]
        if tank is not None and tank > 15:
            return ["Бак водню вказується в кг (зазвичай 5-6 кг)"]
        return []
    if any(v < 1 for v in cons):
        return ["Витрата менша за 1 на 100 км нереалістична для цього типу пального"]
    if tank is not None and tank < 10:
        return ["Об'єм бака менший за 10 л нереалістичний"]
    return []


class CarPatch(CarFields):
    """A change to a critical value sets status to 'partial' until an editor reviews it."""
    status: Literal["verified", "partial", "unverified"] | None = None


class CarCreate(CarFields):
    brand: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=80)
    generation: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)
    body: Body
    fuel: FuelT
    trans_type: TransT
    drive: DriveT


class IssueIn(BaseModel):
    part: str = Field(min_length=1, max_length=200)
    frequency: Literal["часто", "іноді", "рідко"]
    cost: float = Field(0, ge=0, le=100000)


class RoleIn(BaseModel):
    role: Literal["user", "editor", "admin"]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=4000)


class AssistantIn(BaseModel):
    messages: list[ChatTurn] = Field(min_length=1, max_length=20)


class CustomsRatesIn(BaseModel):
    duty_pct: float = Field(10.0, ge=0, le=100)
    vat_pct: float = Field(20.0, ge=0, le=100)
    petrol_eur_per_l: float = Field(50.0, ge=0, le=10000)
    petrol_big_eur_per_l: float = Field(100.0, ge=0, le=10000)
    diesel_eur_per_l: float = Field(75.0, ge=0, le=10000)
    diesel_big_eur_per_l: float = Field(150.0, ge=0, le=10000)
    hybrid_eur: float = Field(100.0, ge=0, le=100000)
    electric_eur_per_kwh: float = Field(1.0, ge=0, le=1000)
    subsistence_minimum_uah: float = Field(3028.0, gt=0, le=100000)


class CustomsIn(BaseModel):
    price: float = Field(gt=0, le=5_000_000)
    currency: Literal["USD", "EUR", "UAH"] = "USD"
    delivery: float = Field(0, ge=0, le=100_000)
    production_year: Year
    fuel: Literal["petrol", "diesel", "hybrid", "electric", "hydrogen"]
    cc: int | None = Field(None, ge=500, le=9000)
    battery_kwh: float | None = Field(None, ge=1, le=250)
    eu_origin: bool = False
    eur_uah: float = Field(48.3, gt=0, le=1000)
    usd_uah: float = Field(41.6, gt=0, le=1000)
    include_pension: bool = True
    rates: CustomsRatesIn = CustomsRatesIn()


class DeliveryRatesIn(BaseModel):
    carrier_base: float = Field(150, ge=0, le=5000)
    carrier_per_km: float = Field(0.55, ge=0, le=10)
    fuel_l_per_100km: float = Field(8, ge=0, le=40)
    fuel_usd_per_l: float = Field(1.85, ge=0, le=10)
    transit_plates: float = Field(180, ge=0, le=5000)
    driver_trip: float = Field(150, ge=0, le=5000)


class DeliveryIn(BaseModel):
    origin: Literal["eu", "us"]
    body: str = Field("sedan", max_length=20)
    fuel: Literal["petrol", "diesel", "hybrid", "electric", "hydrogen"] = "petrol"
    region: str = Field("northeast", max_length=20)
    port: str = Field("klaipeda", max_length=20)
    country: str = Field("germany", max_length=20)
    mode: Literal["carrier", "drive"] = "carrier"
    eur_uah: float = Field(48.3, gt=0, le=1000)
    usd_uah: float = Field(41.6, gt=0, le=1000)
    rates: DeliveryRatesIn = DeliveryRatesIn()


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    pros: str = Field("", max_length=2000)
    cons: str = Field("", max_length=2000)
    car_year: Year | None = None
    owned_years: float | None = Field(None, ge=0, le=60)
    mileage_km: int | None = Field(None, ge=0, le=2_000_000)
    reliability: int | None = Field(None, ge=1, le=5)


class ReviewModerationIn(BaseModel):
    status: Literal["published", "rejected", "pending"]
    reason: str | None = Field(None, max_length=300)


class ScenariosIn(BaseModel):
    slug: str
    env: EnvIn = EnvIn()
    year: Year | None = None
    overrides: OverridesIn = OverridesIn()
    credit: CreditIn | None = None


class CarRequestIn(BaseModel):
    brand: str = Field(min_length=1, max_length=60)
    model: str = Field(min_length=1, max_length=80)
    year: Year | None = None
    details: str = Field("", max_length=500)
    query: str | None = Field(None, max_length=200)
    contact: EmailStr | None = None


class CarRequestModerationIn(BaseModel):
    status: Literal["new", "added", "rejected"]
    slug: str | None = Field(None, max_length=120)
    all_similar: bool = False  # apply to every open request for the same brand and model


class AuctionIn(BaseModel):
    slug: str = Field(max_length=200)
    year: Year | None = None
    auction: Literal["copart", "iaai"] = "copart"
    lot: str | None = Field(None, max_length=20, pattern=r"^[0-9A-Za-z-]*$")
    vin: str | None = Field(None, max_length=20, pattern=r"^[0-9A-Za-z]*$")
    state: str | None = Field(None, max_length=2)
    region: Literal["northeast", "southeast", "midwest", "texas", "west"] | None = None
    port: Literal["klaipeda", "gdynia", "bremerhaven", "odesa"] = "klaipeda"
    odometer_mi: int | None = Field(None, ge=0, le=1_000_000)
    damage: Literal["none", "minor", "hail", "rear", "side", "front", "mechanical", "rollover", "flood", "fire"] = "front"
    run_drive: bool = True
    clean_title: bool = False
    retail_value: float | None = Field(None, gt=0, le=2_000_000)
    # What the same car in good condition sells for in Ukraine, USD: needed for the recommended bid when the catalogue
    # has no prices (see Settings.show_prices); when given it replaces the catalogue estimate.
    market_price: float | None = Field(None, gt=0, le=2_000_000)
    bid: float | None = Field(None, ge=0, le=2_000_000)
    fees_override: float | None = Field(None, ge=0, le=100_000)
    delivery_override: float | None = Field(None, ge=0, le=100_000)
    broker: float = Field(400, ge=0, le=20_000)
    certification: float = Field(250, ge=0, le=20_000)
    registration: float = Field(150, ge=0, le=20_000)
    margin_pct: float = Field(10, ge=0, le=60)
    usd_uah: float = Field(41.6, gt=0, le=1000)
    eur_uah: float = Field(48.3, gt=0, le=1000)
