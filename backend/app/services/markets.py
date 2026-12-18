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
# A value is None (every year) or (first, last) model years the rule applies to, by the year the version came out.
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
# Of those, the models built for the US and also sold in Europe: their petrol, hybrid and electric versions are sold in
# both markets; diesels were, as a rule, offered in Europe only. The rest of the list above is the European range.
US_ORIGIN: dict[str, dict[str, tuple[int, int] | None]] = {
    "Ford": {"Mustang": None, "Explorer": None, "Edge": None, "Bronco": (2021, 9999), "Maverick": (2021, 9999), "GT": None,
             "Probe": None, "Cougar": (1998, 2002), "Transit": (2014, 9999), "Ranger": (2022, 9999), "Mustang Mach-E": None},
    "Chevrolet": {"Camaro": None, "Corvette": None, "Tahoe": None, "TrailBlazer": None, "Trailblazer": None, "Malibu": None,
                  "Cruze": None, "Trax": None, "Volt": None},
    "Jeep": {"Cherokee": None, "Grand Cherokee": None, "Wrangler": None, "Compass": None, "Renegade": None, "Patriot": None,
             "Commander": None},
    "Dodge": {"Journey": None, "Caliber": None, "Nitro": None, "Avenger": None, "Viper": None},
    "Chrysler": {"300": None, "300C": None, "Voyager": None, "Grand Voyager": None, "PT Cruiser": None, "Sebring": None,
                 "Crossfire": None, "Neon": None},
    "Cadillac": {"Escalade": None, "CTS": None, "ATS": None, "SRX": None, "XT5": None, "XT4": None, "CT6": None, "STS": None,
                 "Lyriq": None, "Seville": None, "XLR": None, "Optiq": None},
}
# Generations sold only in the USA: the 1990s Bronco (an EU-listed model), the Crown since 2022 (earlier ones are Japanese).
US_ONLY_YEARS: dict[str, dict[str, tuple[int, int]]] = {"Ford": {"Bronco": (1966, 2020)}, "Toyota": {"Crown": (2022, 9999)}}
# US-only models of brands that are otherwise sold in Europe too.
US_MODELS = {
    "Toyota": {"Tacoma", "Tundra", "Sequoia", "Sienna", "Avalon", "Matrix", "Solara", "Camry Solara", "Echo", "FJ Cruiser",
               "Grand Highlander", "4Runner", "Venza", "Crown Signia"},
    "Honda": {"Odyssey", "Ridgeline", "Passport", "Element", "Clarity", "Prologue", "Pilot", "Crosstour"},
    "Nissan": {"Altima", "Rogue", "Rogue Sport", "Versa", "Frontier", "Titan", "Armada", "Kicks", "Quest", "Xterra"},
    "Hyundai": {"Palisade", "Santa Cruz", "Venue", "Azera"},
    "Kia": {"Telluride", "Cadenza", "K900", "K4"},
    "Mazda": {"CX-50", "CX-70", "CX-90", "Millenia", "Protege"},
    "Subaru": {"Ascent", "Baja"},
    "Volkswagen": {"Atlas", "Atlas Cross Sport", "Taos", "Routan", "Rabbit"},
    "Mitsubishi": {"Outlander Sport", "Raider", "Endeavor"},
    "Isuzu": {"Amigo", "Ascender", "Axiom", "Hombre", "i-Series", "VehiCROSS"},
    "Suzuki": {"Equator", "Forenza", "Reno", "Verona"},
    "Tesla": set(),
}
# Domestic models of other markets (Asia, India, Latin America, Australia) under brands sold in Europe or the USA.
# A value is None (every year) or (first, last) years of the versions it covers.
OTHER_MODELS: dict[str, dict[str, tuple[int, int] | None]] = {
    "Toyota": {m: None for m in ("Agya", "Aqua", "Avanza", "Calya", "Caldina", "Century", "Chaser", "Corona", "Etios", "Glanza",
                                 "Granvia", "Harrier", "Hilux Champ", "Innova", "Ipsum", "Mark II", "Mark X", "Noah", "Premio",
                                 "Probox", "Raize", "Roomy", "Rush", "Sienta", "Vios", "Wish", "Rukus", "bZ3", "bZ3X", "bZ5")}
              | {"Crown": (1955, 2021)},
    "Honda": {m: None for m in ("Airwave", "Amaze", "Avancier", "BR-V", "City", "Crider", "Elevate", "Freed", "Mobilio",
                                "Step WGN", "WR-V", "e:NP2", "e:NS2")},
    "Nissan": {m: None for m in ("Elgrand", "Grand Livina", "Livina", "Magnite", "Platina", "Terra", "Wingroad", "Skyline", "N7",
                                 "Sakura")} | {"Sunny": (2010, 9999), "Almera": (2019, 9999)},
    "Mazda": {m: None for m in ("Biante", "CX-4", "Verisa", "CX-8")},
    "Mitsubishi": {m: None for m in ("Attrage", "Delica", "Destinator", "Xforce", "Xpander", "Diamante")},
    "Subaru": {"Exiga": None},
    "Suzuki": {m: None for m in ("APV", "Brezza", "Ciaz", "Dzire", "Eeco", "Ertiga", "Fronx", "Solio", "S-Presso", "Victoris")}
              | {"Wagon R": (2019, 9999)},
    "Hyundai": {m: None for m in ("Alcazar", "Aura", "Casper", "Custo", "Exter", "Grand i10", "HB20", "Lafesta", "Mufasa",
                                  "Stargazer", "Solaris")},
    "Kia": {m: None for m in ("K8", "Pegas", "Sonet", "Syros", "Ray", "Tasman", "EV5")},
    "Daihatsu": {m: None for m in ("Altis", "Ayla", "Sigra")} | {"Rocky": (2019, 9999)},
    "Isuzu": {"MU-7": None, "MU-X": None},
    "Volkswagen": {m: None for m in ("Ameo", "Gol", "Lamando", "Lavida", "Nivus", "Phideon", "Saveiro", "Taigun", "Talagon", "Tera",
                                     "Viloran", "Virtus", "Pointer", "ID.6", "ID. UNYX")} | {"Vento": (2010, 9999), "Bora": (2008, 9999)},
    "Chevrolet": {m: None for m in ("Agile", "Beat", "Celta", "Classic", "Onix", "Onix Plus", "Prisma", "Sail", "Spin", "Montana",
                                    "Groove", "Monza")} | {"Tracker": (2019, 9999), "S-10": (2012, 9999)},
    "Ford": {m: None for m in ("Everest", "Figo", "Territory", "Equator", "Evos", "Econovan")},
    "Buick": {"Electra E5": None, "GL8": None},
    "Jeep": {"Meridian": None},
    "VinFast": {m: None for m in ("VF 3", "VF 5", "VF e34", "Limo Green")},
}
# Electric versions sold in Europe but not in the USA (the petrol or hybrid versions of the same model may be sold in both).
EV_NOT_US = {
    "Volkswagen": {"ID.3", "ID.5", "ID.7", "ID. Polo", "ID.Cross", "Up!", "Transporter", "Crafter"},
    "Ford": {"Capri", "Explorer", "Explorer EV", "Puma", "Tourneo Courier", "Tourneo Custom", "Transit Custom"},
    "Hyundai": {"Inster", "Ioniq 3"},
    "Kia": {"EV3", "EV4", "PV5"},
    "Mercedes-Benz": {"EQA", "EQV", "VLE", "Citan", "T-Class", "eVito", "Vito"},
    "Mini": {"Aceman"},
    "BMW": {"iX1", "iX2", "iX3"},
    "Nissan": {"Micra", "Townstar", "NV200"},
    "Toyota": {"Urban Cruiser", "ProAce City", "Hilux"},
    "Lexus": {"UX"},
}
# Brands of other markets (China's domestic brands, India, Iran, Malaysia, Australia…).
OTHER_BRANDS = {"Aito", "Arcfox", "Avatr", "Baojun", "Fangchengbao", "Foton", "GAC", "iCar", "Jetta", "Li Auto", "Luxeed", "Neta",
                "Onvo", "Tank", "Wuling", "Xiaomi", "Yangwang", "Zotye", "Qoros", "Tata", "Mahindra", "Hindustan", "Force",
                "Iran Khodro", "Saipa", "Proton", "Perodua", "Bufori", "Holden", "Renault Samsung", "Aurus", "Tenet", "Togg"}
JAPANESE = {"Daihatsu", "Datsun", "Honda", "Isuzu", "Mazda", "Mitsubishi", "Nissan", "Subaru", "Suzuki", "Toyota"}
# Premium and sports brands: their petrol, hybrid and electric versions from 180 hp are, as a rule, sold in both markets.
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


def _in(table: dict, brand: str, model: str, year: int | None) -> bool:
    rule = table.get(brand, {})
    if model not in rule:
        return False
    span = rule[model] if isinstance(rule, dict) else None
    return span is None or year is None or span[0] <= year <= span[1]


def market_of(c: dict) -> str:
    brand, model, name, gen = c["brand"], c["model"], c.get("name") or "", c.get("generation") or ""
    fuel, year = c.get("fuel"), c.get("year_from")
    if "США" in name or "США" in gen or "(US)" in gen or "(US)" in name:
        return "us"
    if brand in OTHER_BRANDS:
        return "other"
    if brand in JAPANESE and c.get("displacement") and c["displacement"] <= 660:
        return "other"  # kei car
    if _in(OTHER_MODELS, brand, model, year):
        return "other"
    if fuel == "electric" and model in EV_NOT_US.get(brand, ()):
        return "eu"
    if c.get("slug") in _both():
        return "both"
    if brand in US_BRANDS or model in US_MODELS.get(brand, ()) or _in(US_ONLY_YEARS, brand, model, year):
        return "us"
    if brand == "Tesla" or (fuel == "electric" and brand in GLOBAL_EV):
        return "both"
    if brand in US_BRANDS_EU_MODELS:
        if _in(US_ORIGIN, brand, model, year):
            return "eu" if fuel == "diesel" else "both"
        return "eu" if model in US_BRANDS_EU_MODELS[brand] else "us"
    if brand in PREMIUM and fuel in ("petrol", "hybrid", "electric") and (c.get("hp") or 0) >= 180:
        return "both"
    return "eu"


def in_market(c: dict, market: str | None) -> bool:
    """market: None or "all" — every car; "eu" / "us" — that market's cars, including the ones sold in both."""
    if not market or market == "all":
        return True
    return c.get("market") in (market, "both")
