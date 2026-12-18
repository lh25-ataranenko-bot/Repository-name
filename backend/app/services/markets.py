"""Which market a modification belongs to: Europe (Ukraine included), the USA, both, or neither.

    eu    sold in Europe or Ukraine
    us    a US-market version (US-only models and brands, versions marked «США» or «US»)
    both  the same version is sold on both sides of the Atlantic
    other a domestic model of another market (China, India, Japanese kei cars…): shown only with «all markets»

The catalogue has no market column, so the market is derived from the brand, the model and the version.
seed/markets.json lists the versions matched against a list of US-market versions (sold in both markets);
everything else follows the rules below. Approximate by design: the rules only steer the Europe/USA filter.
"""

import json
from functools import lru_cache
from pathlib import Path

MARKETS = ("eu", "us", "both", "other")

# Brands sold (almost) only in North America.
US_BRANDS = {"Acura", "Buick", "GMC", "Lincoln", "Mercury", "Oldsmobile", "Plymouth", "Pontiac", "Saturn", "Scion", "Eagle",
             "Ram", "Hummer", "Rivian", "Lucid", "Fisker", "Karma", "Panoz", "Saleen"}
# American brands with a separate European range: models listed here were sold in Europe or Ukraine, the rest are US-only.
US_BRANDS_EU_MODELS = {
    "Ford": {"Focus", "Fiesta", "Mondeo", "Kuga", "Puma", "S-Max", "Galaxy", "C-Max", "B-Max", "Ka", "Ka+", "Fusion", "Transit",
             "Transit Connect", "Transit Custom", "Transit Courier", "Tourneo Connect", "Tourneo Custom", "Tourneo Courier",
             "EcoSport", "Ranger", "Edge", "Explorer", "Mustang", "Mustang Mach-E", "GT", "Bronco", "Escort", "Sierra",
             "Scorpio", "Cougar", "Probe", "Orion", "Maverick", "StreetKa", "Grand C-Max", "Capri", "Explorer EV"},
    "Chevrolet": {"Aveo", "Lacetti", "Cruze", "Captiva", "Orlando", "Spark", "Epica", "Evanda", "Kalos", "Nubira", "Tacuma",
                  "Rezzo", "Lanos", "Niva", "Trax", "Malibu", "Volt", "Camaro", "Corvette", "Tahoe", "TrailBlazer", "Trailblazer"},
    "Jeep": {"Cherokee", "Grand Cherokee", "Wrangler", "Compass", "Renegade", "Patriot", "Commander", "Avenger"},
    "Dodge": {"Journey", "Caliber", "Nitro", "Avenger", "Viper"},
    "Chrysler": {"300", "300C", "Voyager", "Grand Voyager", "PT Cruiser", "Sebring", "Crossfire", "Neon", "Delta", "Ypsilon"},
    "Cadillac": {"Escalade", "CTS", "ATS", "SRX", "XT5", "XT4", "CT6", "STS", "BLS", "Lyriq", "Seville", "XLR", "Optiq"},
}
# US-only models of brands that are otherwise sold in Europe too.
US_MODELS = {
    "Toyota": {"Tacoma", "Tundra", "Sequoia", "Sienna", "Avalon", "Matrix", "Solara", "Echo", "FJ Cruiser", "Grand Highlander",
               "Crown"},
    "Honda": {"Odyssey", "Ridgeline", "Passport", "Element", "Clarity", "Prologue"},
    "Nissan": {"Altima", "Rogue", "Rogue Sport", "Versa", "Frontier", "Titan", "Armada", "Kicks", "Quest"},
    "Hyundai": {"Palisade", "Santa Cruz", "Venue", "Azera"},
    "Kia": {"Telluride", "Cadenza", "K900"},
    "Mazda": {"CX-50", "CX-70", "CX-90"},
    "Subaru": {"Ascent", "Baja"},
    "Volkswagen": {"Atlas", "Atlas Cross Sport", "Taos", "Routan", "Rabbit"},
    "Mitsubishi": {"Outlander Sport", "Raider", "Endeavor"},
    "Tesla": set(),
}
# Brands of other markets (China's domestic brands, India, Iran, Malaysia, Australia…).
OTHER_BRANDS = {"Aito", "Arcfox", "Avatr", "Baojun", "Fangchengbao", "Foton", "GAC", "iCar", "Jetta", "Li Auto", "Luxeed", "Neta",
                "Onvo", "Tank", "Wuling", "Xiaomi", "Yangwang", "Zotye", "Qoros", "Tata", "Mahindra", "Hindustan", "Force",
                "Iran Khodro", "Saipa", "Proton", "Perodua", "Bufori", "Holden", "Renault Samsung", "Aurus", "Tenet", "Togg"}
JAPANESE = {"Daihatsu", "Datsun", "Honda", "Isuzu", "Mazda", "Mitsubishi", "Nissan", "Subaru", "Suzuki", "Toyota"}
# Premium and sports brands: their petrol and hybrid versions from 180 hp are, as a rule, sold in both markets.
PREMIUM = {"BMW", "Mercedes-Benz", "Audi", "Porsche", "Volvo", "Land Rover", "Jaguar", "Mini", "Lexus", "Infiniti", "Genesis",
           "Alfa Romeo", "Maserati", "Bentley", "Rolls-Royce", "Ferrari", "Lamborghini", "Aston Martin", "McLaren", "Lotus",
           "Polestar", "Bugatti", "Maybach", "Alpina"}
# Electric cars of these brands are global models.
GLOBAL_EV = {"Tesla", "Hyundai", "Kia", "Volkswagen", "Nissan", "Ford", "BMW", "Audi", "Mercedes-Benz", "Porsche", "Polestar",
             "Volvo", "Toyota", "Lexus", "Genesis", "Jaguar", "Mini", "Subaru", "VinFast"}


@lru_cache
def _both() -> frozenset[str]:
    path = Path(__file__).resolve().parent.parent / "seed" / "markets.json"
    try:
        return frozenset(json.loads(path.read_text(encoding="utf-8"))["both"])
    except (OSError, ValueError, KeyError):
        return frozenset()


def market_of(c: dict) -> str:
    brand, model, name, gen = c["brand"], c["model"], c.get("name") or "", c.get("generation") or ""
    if "США" in name or "США" in gen or "(US)" in gen or "(US)" in name:
        return "us"
    if brand in OTHER_BRANDS:
        return "other"
    if brand in JAPANESE and c.get("displacement") and c["displacement"] <= 660:
        return "other"  # kei car
    if c.get("slug") in _both():
        return "both"
    if brand in US_BRANDS or model in US_MODELS.get(brand, ()):
        return "us"
    if brand == "Tesla" or (c.get("fuel") == "electric" and brand in GLOBAL_EV):
        return "both"
    if brand in US_BRANDS_EU_MODELS:
        return "eu" if model in US_BRANDS_EU_MODELS[brand] else "us"
    if brand in PREMIUM and c.get("fuel") in ("petrol", "hybrid") and (c.get("hp") or 0) >= 180:
        return "both"
    return "eu"


def in_market(c: dict, market: str | None) -> bool:
    """market: None or "all" — every car; "eu" / "us" — that market's cars, including the ones sold in both."""
    if not market or market == "all":
        return True
    return c.get("market") in (market, "both")
