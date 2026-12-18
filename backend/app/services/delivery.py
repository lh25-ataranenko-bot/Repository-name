"""Approximate delivery of a used car to the Ukrainian border, from the USA or from Europe.

USA:    auction yard → port of loading (land) → ocean container to a European port → port fees,
        unloading and transit documents → car carrier from the port to the Ukrainian border.
        The ocean freight grows with the size of the car (a share of a 40-foot container); an electric
        car pays a dangerous-goods surcharge for its battery.
Europe: car carrier from the country of purchase to the border (a fixed part plus a rate per km),
        or driving it yourself: fuel, transit number plates and insurance.

Every price is a typical figure in US dollars, shown to the user and editable on the page:
freight rates move with the season and fuel prices.
"""

from dataclasses import dataclass
from typing import Any

# Region of the US auction yard: land transport to the port and the port of loading.
US_REGIONS: dict[str, dict[str, Any]] = {
    "northeast": {"label": "Північний схід (Нью-Джерсі, Нью-Йорк, Пенсильванія)", "inland": 300, "port": "Нью-Джерсі"},
    "southeast": {"label": "Південний схід (Джорджія, Флорида, Кароліни)", "inland": 350, "port": "Саванна"},
    "midwest": {"label": "Середній захід (Іллінойс, Огайо, Мічиган)", "inland": 550, "port": "Нью-Джерсі"},
    "texas": {"label": "Техас і південь", "inland": 400, "port": "Х'юстон"},
    "west": {"label": "Західне узбережжя (Каліфорнія, Вашингтон, Аризона)", "inland": 450, "port": "Лос-Анджелес"},
}
# Ocean freight per car (share of a container) from the port of loading to the European port.
OCEAN: dict[str, dict[str, int]] = {
    "Нью-Джерсі": {"klaipeda": 1150, "gdynia": 1200, "bremerhaven": 1050, "odesa": 1600},
    "Саванна": {"klaipeda": 1200, "gdynia": 1250, "bremerhaven": 1100, "odesa": 1650},
    "Х'юстон": {"klaipeda": 1350, "gdynia": 1400, "bremerhaven": 1250, "odesa": 1750},
    "Лос-Анджелес": {"klaipeda": 1950, "gdynia": 2000, "bremerhaven": 1850, "odesa": 2300},
}
# European port: unloading, port fees and transit documents; car carrier to the Ukrainian border.
PORTS: dict[str, dict[str, Any]] = {
    "klaipeda": {"label": "Клайпеда (Литва)", "fees": 450, "to_border": 550},
    "gdynia": {"label": "Гдиня (Польща)", "fees": 450, "to_border": 450},
    "bremerhaven": {"label": "Бремергафен (Німеччина)", "fees": 500, "to_border": 900},
    "odesa": {"label": "Одеса (Україна)", "fees": 600, "to_border": 0},
}
# Size of the car in a container: how much of the ocean freight it pays.
SIZE = {"sedan": 1.0, "liftback": 1.0, "hatch": 1.0, "coupe": 1.0, "cabrio": 1.0, "wagon": 1.05, "crossover": 1.15,
        "minivan": 1.3, "van": 1.4, "pickup": 1.4}
EV_SURCHARGE = 200  # dangerous-goods handling of a traction battery

# Country of purchase in Europe: road distance from its main used-car hub to the Ukrainian border, km.
EU_COUNTRIES: dict[str, dict[str, Any]] = {
    "poland": {"label": "Польща", "km": 350}, "lithuania": {"label": "Литва", "km": 650},
    "czechia": {"label": "Чехія", "km": 750}, "slovakia": {"label": "Словаччина", "km": 400},
    "austria": {"label": "Австрія", "km": 800}, "germany": {"label": "Німеччина", "km": 1300},
    "netherlands": {"label": "Нідерланди", "km": 1550}, "belgium": {"label": "Бельгія", "km": 1500},
    "denmark": {"label": "Данія", "km": 1250}, "sweden": {"label": "Швеція (пором)", "km": 1150},
    "switzerland": {"label": "Швейцарія", "km": 1450}, "france": {"label": "Франція", "km": 1800},
    "italy": {"label": "Італія", "km": 1550}, "spain": {"label": "Іспанія", "km": 2900},
}


@dataclass
class DeliveryRates:
    carrier_base: float = 150.0  # loading and the carrier's fixed part, USD
    carrier_per_km: float = 0.55  # USD per km on a car carrier
    fuel_l_per_100km: float = 8.0  # driving it yourself
    fuel_usd_per_l: float = 1.85
    transit_plates: float = 180.0  # transit number plates with export insurance
    driver_trip: float = 150.0  # getting there: bus or low-cost flight


def calculate(*, origin: str, body: str = "sedan", fuel: str = "petrol", region: str = "northeast", port: str = "klaipeda",
              country: str = "germany", mode: str = "carrier", usd_uah: float = 41.6, eur_uah: float = 48.3,
              rates: DeliveryRates | None = None) -> dict[str, Any]:
    r = rates or DeliveryRates()
    lines: list[tuple[str, str, float]] = []
    if origin == "us":
        if region not in US_REGIONS or port not in PORTS:
            raise ValueError("Оберіть регіон аукціону та порт прибуття")
        reg, p = US_REGIONS[region], PORTS[port]
        k = SIZE.get(body, 1.15)
        ocean = OCEAN[reg["port"]][port] * k
        lines.append(("Доставка з аукціону в порт", f"{reg['label']} → порт {reg['port']}", reg["inland"]))
        lines.append(("Морський фрахт", f"{reg['port']} → {p['label']}, контейнер" + (f", коефіцієнт розміру {k:g}" if k != 1 else ""), ocean))
        if fuel in ("electric", "hybrid"):
            lines.append(("Перевезення батареї", "надбавка за небезпечний вантаж (тягова батарея)", EV_SURCHARGE if fuel == "electric" else EV_SURCHARGE / 2))
        lines.append(("Порт: розвантаження, збори, транзитні документи", p["label"], p["fees"]))
        if p["to_border"]:
            lines.append(("Автовоз до кордону України", f"{p['label']} → кордон", p["to_border"]))
    elif origin == "eu":
        if country not in EU_COUNTRIES:
            raise ValueError("Оберіть країну купівлі")
        c = EU_COUNTRIES[country]
        if mode == "drive":
            fuel_cost = c["km"] * r.fuel_l_per_100km / 100 * r.fuel_usd_per_l
            lines.append(("Дорога до авто", "автобус або лоукост", r.driver_trip))
            lines.append(("Транзитні номери й страховка", "на час перегону", r.transit_plates))
            lines.append(("Пальне", f"{c['km']} км × {r.fuel_l_per_100km:g} л/100 км × ${r.fuel_usd_per_l:g}", fuel_cost))
        else:
            lines.append(("Автовоз до кордону України", f"{c['label']}: {c['km']} км × ${r.carrier_per_km:g} + ${r.carrier_base:g} завантаження",
                          r.carrier_base + c["km"] * r.carrier_per_km))
    else:
        raise ValueError("Звідки їде авто: eu або us")
    total = sum(v for _, _, v in lines)

    def money(usd: float) -> dict[str, float]:
        return {"usd": round(usd), "eur": round(usd * usd_uah / eur_uah), "uah": round(usd * usd_uah)}

    days = {"us": "6–10 тижнів", "eu": "3–7 днів" if mode == "carrier" else "1–3 дні"}[origin]
    return {"lines": [{"label": l, "how": h, **money(v)} for l, h, v in lines], "total": money(total), "days": days}


def options() -> dict[str, Any]:
    return {
        "us_regions": [{"key": k, "label": v["label"], "port": v["port"]} for k, v in US_REGIONS.items()],
        "ports": [{"key": k, "label": v["label"]} for k, v in PORTS.items()],
        "eu_countries": [{"key": k, "label": v["label"], "km": v["km"]} for k, v in EU_COUNTRIES.items()],
    }
