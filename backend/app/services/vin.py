"""VIN decoding and matching a VIN to the catalogue's modifications.

Offline: the manufacturer from the WMI (first 3 characters), the model year (10th character), the check digit (9th character,
mandatory for North American VINs) and what the descriptor part (positions 4–9) says — model, generation, engine, body and
drive — from the makers' code tables in seed/vin_vds.json (built by scripts/vin/build_vds.py from Wikibooks and our own
tables), plus Tesla, Volkswagen group platform and Mercedes-Benz chassis codes.
Online (optional): NHTSA vPIC, the free decoder of the US road safety agency. It knows every car sold in North America
(model, engine, drive, body) and the manufacturer of most others. When it is unreachable the offline part still works.
"""

import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..years import max_year, this_year

YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY123456789"  # the 10th character repeats every 30 years
TRANSLIT = {**{str(d): d for d in range(10)}, **dict(zip("ABCDEFGH", range(1, 9))), **dict(zip("JKLMN", range(1, 6))),
            "P": 7, "R": 9, **dict(zip("STUVWXYZ", range(2, 10)))}
WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]

# WMI → brand. Several WMIs are shared (one plant builds several brands): those map to a list.
_WMI_RAW = """
1FA 1FB 1FC 1FD 1FM 1FT 1FU 1FV 1ZV 2FA 2FM 2FT 3FA 3FE 3FM 3FT MAJ MNB NM0 WF0 WF1 PE1 6FP:Ford
1LN 1LJ 2LM 3LN 5LM 5LT:Lincoln
1ME 2ME 4M2:Mercury
1G1 1GC 1GB 1GN 1G0 2G1 2GC 2GN 3G1 3GC 3GN KL1 KL7 KL8 KLA 6G1 8AG 9BG:Chevrolet
1GT 1GD 1GK 2GK 2GT 3GK 3GT:GMC
1G6 1GY:Cadillac
1G4 2G4 4G4 KL4 LRB 5GA:Buick
1G2 2G2 5Y2:Pontiac
1G3 2G3:Oldsmobile
1G8 5GZ:Saturn
5GR 5GT:Hummer
1C3 2C3 3C3:Chrysler,Dodge,Fiat
1C4 2C4 3C4:Chrysler,Dodge,Jeep
1C6 3C6 3C7 2C6 3D7:Ram
1J4 1J8 ZAC:Jeep
1B3 1B4 1B7 2B3 2B4 2B7 1D3 1D4 1D7 1D8 2D3 2D4 2D8 3D4:Dodge
1P3 1P4 2P4:Plymouth
2A4 2A8 2C8 1A4 1A8:Chrysler
5YJ 7SA LRW XP7 7G2:Tesla
7FC 7PD:Rivian
50E:Lucid
JTD JTE JTK JTL JTM JTN JT2 JT3 JT4 JT5 JT6 JT7 JT8 4T1 4T3 4T4 5TB 5TD 5TE 5TF 2T1 2T2 2T3 SB1 NMT VNK AHT MR0 MR1 MHF YAR 6T1 8AJ 9BR LTV LVG RKL:Toyota
JTH JTJ 2T6 58A 58B:Lexus
JHM JHL JHG JHN 1HG 2HG 2HK 2HJ 3HG 5FN 5FP 5J6 5KB 19X SHH SHS MRH MAK MHR LHG LVH NLA:Honda
JH4 19U 5J8 2HN 19V:Acura
JN1 JN3 JN6 JN8 1N4 1N6 3N1 3N6 5N1 SJN VSK VWA MDH 4N2 MNT VNV:Nissan
JNK JNR 5N3 5N7:Infiniti
JM0 JM1 JM2 JM3 JM6 JM7 JMZ 4F2 4F4 3MZ 3MD 3MV 7MM MM0 MM6 MM7 MM8 PE3:Mazda
JF1 JF2 JF3 JF4 4S3 4S4 4S6:Subaru
JA3 JA4 JA7 JMB JMY JMP JE3 4A3 4A4 ML3 MMB MMT XMC:Mitsubishi
JS1 JS2 JS3 JS4 JSA TSM VSE MA3 MBH KL5 2S3:Suzuki
JAA JAC JAL 4S2 MP1:Isuzu
JDA JD1 JD2 MHK:Daihatsu
KMH KM8 KMF KMJ 5NP 5NM 5NT TMA NLH MAL Z94 X7M LBE:Hyundai
KMT KMU:Genesis
KNA KNC KND KNE KNH U5Y U6Y 5XX 5XY 3KP 3KM XWE MS0:Kia
KPT KPA KPH:SsangYong
KLY KLZ:Daewoo
WVW WVG WV1 WV2 WV3 3VW 3VV 1VW 9BW 9BV AAV XW8 LFV LSV MEX 8AW:Volkswagen
WAU WA1 WAP WUA TRU 93U LFA:Audi
TMB TMP TM9 XW8T:Skoda
VSS:Seat,Cupra
WBA WBS WBX WBY WB1 4US 5UX 5UM 5YM LBV X4X:BMW
WMW WMZ:Mini
WDB WDC WDD WDF WDA WDY W1K W1N W1V W1X W1Y W1W W1Z W2W 4JG 55S 55W NMB VSA LE4:Mercedes-Benz
WME:Smart
WP0 WP1:Porsche
SAL SAD:Land Rover
SAJ SAX:Jaguar
SCC:Lotus
SCF:Aston Martin
SCA SLA:Rolls-Royce
SCB SJA:Bentley
SBM:McLaren
ZFF ZDF:Ferrari
ZHW:Lamborghini
ZAM ZAP:Maserati
ZAR:Alfa Romeo
ZFA ZFC ZFB NM4 9BD:Fiat
ZLA:Lancia
VF1 VF2 VF6 VF8 8A1 93Y X7L:Renault
KNM:Renault Samsung
VF3 VR3 VGA 8AD 936:Peugeot
VF7 VR7 935 8BC:Citroen
VR1:DS
UU1 UU3:Dacia
YV1 YV2 YV4 LYV LVY 7JR 7JD:Volvo
YS3 YK1:Saab
W0L W0V W0S VXK VXE:Opel
SAR SAX:Rover
SCE:Spyker
LGX LC0 LGXC:BYD
LVV LNN LVT:Chery
L6T LB3 LB2:Geely
LGW:Great Wall,Haval
LSJ SDP:MG
LJ1 LJ8:JAC
LDC LGB LGJ:Dongfeng
LS5 LS4 LS6:Changan
LFP:Hongqi
LNB:BAIC
LURJ LUR:Exeed
LMG:GAC
LSG:Buick,Chevrolet,Cadillac
LBV:BMW
LPS:Polestar
YSM:Polestar
LRB:Buick
LJD:Kia
LZW:Wuling
LNP:Nio
LMX:Xpeng
L1N:Xpeng
LK6:Leapmotor
XTA:Lada
XTH:GAZ
XTT:UAZ
Y6D:ZAZ
X9F:Ford
XWB:Ravon
MAT:Tata
MA1:Mahindra
NM0:Ford
RL4 RLL:VinFast
"""
WMI: dict[str, list[str]] = {}
for _line in _WMI_RAW.strip().splitlines():
    _codes, _brands = _line.rsplit(":", 1)
    for _code in _codes.split():
        WMI.setdefault(_code[:3], _brands.split(","))

# Country of the plant by the first one or two characters (ISO 3780 regions).
COUNTRY = [("1", "США"), ("4", "США"), ("5", "США"), ("2", "Канада"), ("3", "Мексика"), ("J", "Японія"), ("KL", "Корея"),
           ("KM", "Корея"), ("KN", "Корея"), ("KP", "Корея"), ("L", "Китай"), ("MA", "Індія"), ("MB", "Індія"), ("MP", "Таїланд"),
           ("MR", "Таїланд"), ("MH", "Індонезія"), ("NM", "Туреччина"), ("NL", "Туреччина"), ("SA", "Велика Британія"),
           ("SB", "Велика Британія"), ("SC", "Велика Британія"), ("SU", "Польща"), ("TM", "Чехія"), ("TR", "Угорщина"),
           ("TS", "Угорщина"), ("UU", "Румунія"), ("U5", "Словаччина"), ("U6", "Словаччина"), ("VF", "Франція"), ("VR", "Франція"),
           ("VS", "Іспанія"), ("VN", "Франція"), ("W", "Німеччина"), ("X7", "Росія"), ("XT", "Росія"), ("XW", "Росія"),
           ("YS", "Швеція"), ("YV", "Швеція"), ("Y6", "Україна"), ("Z", "Італія"), ("9B", "Бразилія"), ("8A", "Аргентина"),
           ("6", "Австралія"), ("7", "США"), ("RL", "В'єтнам")]

# Model codes in the VIN itself.
TESLA = {"S": "Model S", "X": "Model X", "3": "Model 3", "Y": "Model Y", "C": "Cybertruck", "R": "Roadster"}
# Volkswagen group: characters 7–8 are the platform code (WVWZZZ1KZ… = Golf V).
VAG = {
    "1J": ("Volkswagen", "Golf", "Mk4"), "1K": ("Volkswagen", "Golf", "Mk5"), "5K": ("Volkswagen", "Golf", "Mk6"),
    "AU": ("Volkswagen", "Golf", "Mk7"), "BA": ("Volkswagen", "Golf", "Mk7"), "CD": ("Volkswagen", "Golf", "Mk8"),
    "3B": ("Volkswagen", "Passat", "B5"), "3C": ("Volkswagen", "Passat", ""), "3G": ("Volkswagen", "Passat", "B8"),
    "CB": ("Volkswagen", "Passat", "B9"), "6R": ("Volkswagen", "Polo", ""), "AW": ("Volkswagen", "Polo", ""),
    "9N": ("Volkswagen", "Polo", ""), "1T": ("Volkswagen", "Touran", ""), "5T": ("Volkswagen", "Touran", ""),
    "5N": ("Volkswagen", "Tiguan", "5N"), "AD": ("Volkswagen", "Tiguan", "AD1"), "BJ": ("Volkswagen", "Tiguan", "AD1"),
    "CT": ("Volkswagen", "Tiguan", "CT1"), "7L": ("Volkswagen", "Touareg", ""), "7P": ("Volkswagen", "Touareg", ""),
    "CR": ("Volkswagen", "Touareg", ""), "7N": ("Volkswagen", "Sharan", ""), "2K": ("Volkswagen", "Caddy", ""),
    "SA": ("Volkswagen", "Caddy", ""), "7H": ("Volkswagen", "Transporter", ""), "7E": ("Volkswagen", "Transporter", ""),
    "SG": ("Volkswagen", "Transporter", ""), "13": ("Volkswagen", "Scirocco", ""), "16": ("Volkswagen", "Jetta", ""),
    "1F": ("Volkswagen", "Eos", ""), "3D": ("Volkswagen", "Phaeton", ""), "A1": ("Volkswagen", "T-Roc", ""),
    "C1": ("Volkswagen", "T-Cross", ""), "E1": ("Volkswagen", "ID.3", ""), "E2": ("Volkswagen", "ID.4", ""),
    "3H": ("Volkswagen", "Arteon", ""), "35": ("Volkswagen", "Passat CC", ""), "2H": ("Volkswagen", "Amarok", ""),
    "1U": ("Skoda", "Octavia", "1U"), "1Z": ("Skoda", "Octavia", "A5"), "5E": ("Skoda", "Octavia", "A7"),
    "NX": ("Skoda", "Octavia", "A8"), "3U": ("Skoda", "Superb", "3U"), "3T": ("Skoda", "Superb", "3T"),
    "3V": ("Skoda", "Superb", "B8"), "NS": ("Skoda", "Kodiaq", ""), "NU": ("Skoda", "Karoq", ""),
    "6Y": ("Skoda", "Fabia", ""), "5J": ("Skoda", "Fabia", ""), "NJ": ("Skoda", "Fabia", ""), "PJ": ("Skoda", "Fabia", ""),
    "5L": ("Skoda", "Yeti", ""), "NH": ("Skoda", "Rapid", ""), "NW": ("Skoda", "Scala", ""), "NE": ("Skoda", "Kamiq", ""),
    "5A": ("Skoda", "Enyaq", ""), "8L": ("Audi", "A3", ""), "8P": ("Audi", "A3", ""), "8V": ("Audi", "A3", ""),
    "GY": ("Audi", "A3", ""), "8Y": ("Audi", "A3", ""), "8D": ("Audi", "A4", "B5"), "8E": ("Audi", "A4", ""),
    "8K": ("Audi", "A4", "B8"), "8W": ("Audi", "A4", "B9"), "4B": ("Audi", "A6", "C5"), "4F": ("Audi", "A6", "C6"),
    "4G": ("Audi", "A6", "C7"), "4A": ("Audi", "A6", "C8"), "4E": ("Audi", "A8", ""), "4H": ("Audi", "A8", ""),
    "4N": ("Audi", "A8", ""), "8T": ("Audi", "A5", ""), "F5": ("Audi", "A5", ""), "8R": ("Audi", "Q5", ""),
    "FY": ("Audi", "Q5", ""), "4L": ("Audi", "Q7", ""), "4M": ("Audi", "Q7", ""), "8U": ("Audi", "Q3", ""),
    "F3": ("Audi", "Q3", ""), "GE": ("Audi", "e-tron", ""), "8X": ("Audi", "A1", ""), "GB": ("Audi", "A1", ""),
    "8J": ("Audi", "TT", ""), "FV": ("Audi", "TT", ""), "1P": ("Seat", "Leon", ""), "5F": ("Seat", "Leon", ""),
    "KL": ("Seat", "Leon", ""), "6L": ("Seat", "Ibiza", ""), "6J": ("Seat", "Ibiza", ""), "KJ": ("Seat", "Ibiza", ""),
    "5P": ("Seat", "Altea", ""), "KH": ("Seat", "Arona", ""),
}
# Mercedes-Benz: characters 4–6 are the chassis number (WDD2050… = W205).
MERCEDES = {
    "202": ("C-Class", "W202"), "203": ("C-Class", "W203"), "204": ("C-Class", "W204"), "205": ("C-Class", "W205"),
    "206": ("C-Class", "W206"), "124": ("E-Class", "W124"), "210": ("E-Class", "W210"), "211": ("E-Class", "W211"),
    "212": ("E-Class", "W212"), "207": ("E-Class", ""), "213": ("E-Class", "W213"), "238": ("E-Class", ""),
    "214": ("E-Class", "W214"), "140": ("S-Class", "W140"), "220": ("S-Class", "W220"), "221": ("S-Class", "W221"),
    "222": ("S-Class", "W222"), "223": ("S-Class", "W223"), "163": ("GLE", ""), "164": ("GLE", ""), "166": ("GLE", "W166"),
    "167": ("GLE", "167"), "292": ("GLE", ""), "253": ("GLC", ""), "254": ("GLC", ""), "156": ("GLA", ""), "247": ("GLB", ""),
    "176": ("A-Class", ""), "177": ("A-Class", ""), "169": ("A-Class", ""), "168": ("A-Class", ""), "245": ("B-Class", ""),
    "246": ("B-Class", ""), "117": ("CLA", ""), "118": ("CLA", ""), "219": ("CLS", ""), "218": ("CLS", ""), "257": ("CLS", ""),
    "463": ("G-Class", ""), "465": ("G-Class", ""), "251": ("R-Class", ""), "209": ("CLK", ""), "208": ("CLK", ""),
    "170": ("SLK", ""), "171": ("SLK", ""), "172": ("SLK", ""), "230": ("SL", ""), "231": ("SL", ""), "906": ("Sprinter", ""),
    "907": ("Sprinter", ""), "910": ("Sprinter", ""), "639": ("Vito", ""), "447": ("V-Class", ""), "164G": ("GL", ""),
    "243": ("EQA", ""), "293": ("EQC", ""), "297": ("EQS", ""), "295": ("EQE", ""), "294": ("EQE SUV", ""), "296": ("EQS SUV", ""),
    "166G": ("GLS", ""), "167G": ("GLS", ""),
}
# Makers whose European VINs carry no model year (the 10th character is part of the serial number).
NO_YEAR_EU = {"Mercedes-Benz", "Smart", "Renault", "Dacia", "Nissan", "Infiniti"}
# Ford of Europe puts the year in the 11th character and the month in the 12th (WF0AXXGCDA8…).
FORD_EU = {"WF0", "WF1", "SFA", "VS6", "NM0", "X9F", "MAJ", "PR8", "LVS"}
FUEL_NHTSA = {"gasoline": "petrol", "diesel": "diesel", "electric": "electric", "flexible fuel vehicle (ffv)": "petrol",
              "compressed natural gas (cng)": "petrol", "hydrogen": "hydrogen", "fuel cell": "hydrogen"}


def clean(vin: str) -> str:
    return re.sub(r"[\s-]", "", vin or "").upper()


def check_digit(v: str) -> str | None:
    try:
        s = sum(TRANSLIT[ch] * w for ch, w in zip(v, WEIGHTS))
    except KeyError:
        return None
    r = s % 11
    return "X" if r == 10 else str(r)


def country_of(v: str) -> str | None:
    for prefix, name in sorted(COUNTRY, key=lambda p: -len(p[0])):
        if v.startswith(prefix):
            return name
    return None


def north_american(v: str) -> bool:
    return v[:1] in "12345" or v[:1] == "7"


def model_year(v: str) -> int | None:
    """Model year from the 10th character. North American VINs say which 30-year cycle by the 7th character
    (a digit: 1980–2009, a letter: 2010–2039); otherwise the latest year that is not in the future."""
    pos = 10 if v[:3] in FORD_EU else 9
    i = YEAR_CODES.find(v[pos]) if len(v) > pos else -1
    if i < 0:
        return None
    options = [1980 + i, 2010 + i]
    if north_american(v) and len(v) >= 7:
        return options[0] if v[6].isdigit() else options[1]
    good = [y for y in options if y <= max_year()]
    return good[-1] if good else None


def offline_model(v: str, brands: list[str]) -> dict[str, str] | None:
    if "Tesla" in brands and len(v) > 3 and v[3] in TESLA:
        return {"brand": "Tesla", "model": TESLA[v[3]], "generation": ""}
    if brands and set(brands) & {"Volkswagen", "Audi", "Skoda", "Seat", "Cupra"} and v[6:8] in VAG:
        b, m, g = VAG[v[6:8]]
        return {"brand": b, "model": m, "generation": g}
    if "Mercedes-Benz" in brands and v[3:6] in MERCEDES:
        m, g = MERCEDES[v[3:6]]
        return {"brand": "Mercedes-Benz", "model": m, "generation": g}
    return None


SEED = Path(__file__).resolve().parent.parent / "seed" / "vin_vds.json"
POS_LABEL = {"m": "модель", "e": "двигун", "b": "кузов", "d": "привід"}


@lru_cache(maxsize=1)
def vds_tables() -> list[dict[str, Any]]:
    try:
        return json.loads(SEED.read_text(encoding="utf-8"))["sections"]
    except (OSError, ValueError, KeyError):
        return []


def _year_ok(y0: int | None, y1: int | None, year: int | None) -> bool:
    return not year or not y0 or y0 - 1 <= year <= (y1 or 2100) + 1


def descriptor(v: str, brands: list[str], year: int | None) -> dict[str, Any] | None:
    """Model, generation, years, engine, body and drive that the maker's code tables give for this VIN."""
    if not brands:
        return None
    na_format = north_american(v) or check_digit(v) == v[8]
    votes: dict[tuple[str, str], int] = {}
    gens: dict[tuple[str, str], set[str]] = {}
    spans: dict[tuple[str, str], list[tuple[int | None, int | None]]] = {}
    later: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    model_lines: list[dict[str, str]] = []
    for sec in vds_tables():
        if sec["scope"] == "na" and not na_format or sec["scope"] == "intl" and north_american(v):
            continue
        if sec.get("wmi") and v[:3] not in sec["wmi"]:
            continue
        if not set(sec["brands"]) & set(brands):
            continue
        w = sec.get("when")  # the table holds only when another position has one of these characters
        if w and v[w["pos"] - 1] not in w["in"]:
            continue
        a, b = sec["pos"]
        items = sec["codes"].get(v[a - 1:b])
        if not items:
            continue
        if "m" in sec["f"]:
            seen = set()
            texts: list[str] = []
            for it in items:
                for row in it.get("m", []):
                    key = (row[0], row[1])
                    if row[0] not in brands or not _year_ok(row[2], row[3], year):
                        continue
                    if it["t"] not in texts:
                        texts.append(it["t"])
                    spans.setdefault(key, []).append((row[2], row[3]))
                    if len(row) > 4:
                        gens.setdefault(key, set()).add(row[4])
                    if key not in seen:
                        seen.add(key)
                        votes[key] = votes.get(key, 0) + 1
            if texts and not set(sec["f"]) & {"e", "b", "d"}:
                model_lines.append({"pos": f"{a}" if a == b else f"{a}–{b}", "code": v[a - 1:b], "what": "модель", "text": " | ".join(texts[:3])})
        if set(sec["f"]) & {"e", "b", "d"}:
            later.append((sec, items))
    if not votes and not later:
        return None
    top = max(votes.values()) if votes else 0
    models = [k for k, n in votes.items() if n == top]
    chosen = set(models)
    engines: list[dict[str, Any]] = []
    bodies: set[str] = set()
    drives: set[str] = set()
    lines: list[dict[str, str]] = list(model_lines)
    for sec, items in later:
        fit = []
        for it in items:
            rows = it.get("m")
            if rows:
                if not any((r[0], r[1]) in chosen and _year_ok(r[2], r[3], year) for r in rows):
                    continue
            elif "y" in it and not _year_ok(it["y"][0], it["y"][1], year):
                continue
            fit.append(it)
        if not fit or len(fit) > 6:
            continue
        a, b = sec["pos"]
        what = ", ".join(POS_LABEL[f] for f in sec["f"] if f != "m" or "e" in sec["f"])
        lines.append({"pos": f"{a}" if a == b else f"{a}–{b}", "code": v[a - 1:b], "what": what, "text": " | ".join(i["t"] for i in fit[:3])})
        if "e" in sec["f"]:
            for it in fit:
                e = {k: it[k] for k in ("cc", "hp", "fuel") if k in it}
                if e and e not in engines:
                    engines.append(e)
        bodies |= {it["body"] for it in fit if it.get("body")}
        drives |= {it["drive"] for it in fit if it.get("drive")}
    out: dict[str, Any] = {"models": [{"brand": k[0], "model": k[1], "generation": " / ".join(sorted(gens.get(k, ()))) or None,
                                       "years": _merge(spans.get(k, []))} for k in models],
                           "engine": engines[0] if len(engines) == 1 else None, "engines": engines if len(engines) > 1 else [],
                           "body": next(iter(bodies)) if len(bodies) == 1 else None,
                           "drive": next(iter(drives)) if len(drives) == 1 else None,
                           "lines": sorted(lines, key=lambda x: int(x["pos"].split("–")[0]))}
    return out


def _merge(spans: list[tuple[int | None, int | None]]) -> list[int | None] | None:
    """The widest range the tables give: [from, to] (to = None: still made)."""
    if not spans or any(not s[0] for s in spans):
        return None
    known = spans
    return [min(s[0] for s in known), None if any(s[1] is None for s in known) else max(s[1] for s in known)]


def decode(vin: str) -> dict[str, Any]:
    """Everything that can be read from the VIN without a network."""
    v = clean(vin)
    errors: list[str] = []
    notes: list[str] = []
    if len(v) != 17:
        errors.append(f"VIN має містити 17 символів, зараз {len(v)}.")
    if re.search(r"[IOQ]", v):
        errors.append("Літери I, O і Q у VIN не використовуються: можливо, це 1 або 0.")
    if re.search(r"[^A-HJ-NPR-Z0-9IOQ]", v):
        errors.append("VIN містить недопустимі символи.")
    out: dict[str, Any] = {"vin": v, "valid": not errors, "errors": errors, "notes": notes, "brands": [], "country": None,
                           "model_year": None, "check_digit_ok": None, "north_american": False, "model": None,
                           "descriptor": None, "parts": []}
    if errors:
        return out
    out["north_american"] = north_american(v)
    out["country"] = country_of(v)
    out["brands"] = WMI.get(v[:3], [])
    out["model_year"] = model_year(v)
    cd = check_digit(v)
    out["check_digit_ok"] = cd == v[8]
    if not out["check_digit_ok"]:
        if out["north_american"]:
            errors.append(f"Контрольний символ не збігається (9-й символ «{v[8]}», має бути «{cd}»): у VIN помилка або він підроблений.")
            out["valid"] = False
        else:
            notes.append("Європейські та азійські виробники не завжди використовують контрольний 9-й символ, тож його не перевіряємо.")
    if not out["brands"]:
        notes.append(f"Код виробника {v[:3]} відсутній у нашому довіднику.")
    if out["model_year"] and not out["north_american"] and set(out["brands"]) & NO_YEAR_EU:
        notes.append(f"{out['brands'][0]} у VIN для Європи не кодує модельний рік: 10-й символ означає інше.")
        out["model_year"] = None
    if out["model_year"] and not out["north_american"]:
        notes.append(f"Модельний рік за 10-м символом — {out['model_year']}. У частини європейських авто цей символ не означає рік.")
    out["model"] = offline_model(v, out["brands"])
    vds = descriptor(v, out["brands"], out["model_year"])
    out["descriptor"] = vds
    if vds and not out["model"] and len(vds["models"]) == 1:
        m = vds["models"][0]
        out["model"] = {"brand": m["brand"], "model": m["model"], "generation": m["generation"] or ""}
    out["parts"] = parts(v, out)
    return out


_CACHE: dict[str, str] = {}


def _nhtsa(v: str, timeout: float) -> str | None:
    """Raw vPIC answer; successful answers are kept for the life of the process, failures are retried next time."""
    if v in _CACHE:
        return _CACHE[v]
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{v}?format=json"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:  # noqa: S310 (fixed https host)
            raw = r.read().decode("utf-8")
    except Exception:  # noqa: BLE001 — offline decoding is the fallback
        return None
    if len(_CACHE) > 5000:
        _CACHE.clear()
    _CACHE[v] = raw
    return raw


def nhtsa(v: str, timeout: float = 6.0) -> dict[str, Any] | None:
    """Model, engine and body from NHTSA vPIC; None when it is unreachable or knows nothing about the VIN."""
    raw = _nhtsa(v, timeout)
    if raw is None:
        return None
    try:
        r = json.loads(raw)["Results"][0]
    except (ValueError, KeyError, IndexError):
        return None
    return parse_nhtsa(r)


def _num(x: Any) -> float | None:
    try:
        return float(x) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def parse_nhtsa(r: dict[str, Any]) -> dict[str, Any] | None:
    make, model = (r.get("Make") or "").strip(), (r.get("Model") or "").strip()
    if not make:
        return None
    fuel = FUEL_NHTSA.get((r.get("FuelTypePrimary") or "").lower())
    if fuel and (r.get("ElectrificationLevel") or "").lower().startswith(("hev", "phev", "strong hev", "mild hev")):
        fuel = "hybrid"
    if (r.get("FuelTypeSecondary") or "").lower() == "electric" and fuel == "petrol":
        fuel = "hybrid"
    disp = _num(r.get("DisplacementCC")) or ((_num(r.get("DisplacementL")) or 0) * 1000 or None)
    drive = (r.get("DriveType") or "").upper()
    hp = _num(r.get("EngineHP")) or ((_num(r.get("EngineKW")) or 0) * 1.36 or None)
    if not hp and fuel == "electric":  # "Front Motor: 1XM 150kW, Rear Motor: 1YM 80 kW" → the motors together
        kw = [float(k) for k in re.findall(r"(\d{2,3}(?:\.\d)?)\s*kw", (r.get("OtherEngineInfo") or "").lower())]
        hp = sum(kw) * 1.36 if kw else None
    ts = (r.get("TransmissionStyle") or "").lower()
    trans = "manual" if ts.startswith("manual") else "automatic" if ts else None
    return {
        "make": make, "model": model, "trim": (r.get("Trim") or "").strip() or None,
        "year": int(_num(r.get("ModelYear")) or 0) or None, "displacement": round(disp) if disp else None, "fuel": fuel,
        "hp": round(hp) if hp else None, "trans": trans, "series": (r.get("Series") or "").strip() or None,
        "battery": _num(r.get("BatteryKWh")),
        "drive": "AWD" if any(k in drive for k in ("AWD", "4WD", "4X4", "ALL")) else "RWD" if "RWD" in drive or "REAR" in drive
        else "FWD" if "FWD" in drive or "FRONT" in drive else None,
        "body": _val(r.get("BodyClass") or "", "body"), "cylinders": int(_num(r.get("EngineCylinders")) or 0) or None,
        "plant": ", ".join(x for x in (r.get("PlantCity"), r.get("PlantCountry")) if x) or None,
        "error": (r.get("ErrorText") or "").strip() or None,
        "details": details(r),
    }


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("class", ""))


def brand_of(make: str, brands: list[str]) -> str | None:
    m = _norm(make)
    for b in brands:
        if _norm(b) == m:
            return b
    return None


TRIM_WORDS = {"xdrive", "sdrive", "4matic", "quattro", "4motion", "awd", "fwd", "rwd", "4wd", "hybrid", "phev", "turbo", "gti", "amg", "rs"}


def match(cars: list[dict[str, Any]], *, brand: str, model: str | None, year: int | None, generation: str | None = None,
          displacement: int | None = None, fuel: str | None = None, hp: int | None = None, drive: str | None = None,
          north_american: bool = False, exact_model: bool = False, years_hint: list[int | None] | None = None,
          body: str | None = None, trim: str | None = None, trans: str | None = None, battery: float | None = None,
          limit: int = 8) -> list[tuple[int, dict[str, Any]]]:
    """Catalogue modifications that fit the decoded VIN, best first, with a 0–100 score."""
    nm = _norm(model or "")
    # the trim names the version: «450e Luxury/Premium» → 450e, «320i xDrive» → 320i, xdrive; words like Luxury say nothing
    tokens = {t for t in re.findall(r"[a-z0-9.]+", (trim or "").lower()) if re.search(r"\d", t) or t in TRIM_WORDS}
    out: list[tuple[int, dict[str, Any]]] = []
    for c in cars:
        if c["brand"] != brand:
            continue
        s = 0
        if nm:
            cm = _norm(c["model"])
            if exact_model and c["model"].lower() != (model or "").lower():
                continue
            if cm == nm:
                s += 40
            elif not exact_model and len(cm) >= 2 and (cm in nm or nm in cm):
                s += 25
            else:
                continue
        if year and c.get("year_from"):
            yt = c.get("year_to") or max_year()
            if c["year_from"] <= year <= yt:
                s += 20
            elif c["year_from"] - 1 <= year <= yt + 1:
                s += 8  # the model year can run one year ahead of the calendar year
            else:
                continue
        if not year and years_hint and years_hint[0] and c.get("year_from"):
            # the code tables say when this model code was made: prefer generations made in those years
            yt, ht = c.get("year_to") or max_year(), years_hint[1] or max_year()
            overlap = min(yt, ht) - max(c["year_from"], years_hint[0]) + 1
            s += -15 if overlap <= 0 else 12 if overlap >= min(3, yt - c["year_from"] + 1) else 4
        if generation and any(g.strip().lower() in (c.get("generation") or "").lower() for g in generation.split("/") if g.strip()):
            s += 10
        if body and c.get("body"):
            s += 4 if c["body"] == body else -3
        if displacement and c.get("displacement"):
            d = abs(c["displacement"] - displacement)
            s += 12 if d <= 60 else 6 if d <= 160 else -6
        if fuel and c.get("fuel"):
            s += 8 if c["fuel"] == fuel else -10
        if hp and c.get("hp"):
            s += 6 if abs(c["hp"] - hp) <= max(10, hp * 0.08) else 0
        if drive and c.get("drive"):
            s += 6 if c["drive"] == drive else -10  # the VIN's drive is reliable: a front-drive version is not this car
        if tokens:
            name = set(re.findall(r"[a-z0-9.]+", (c.get("name") or "").lower()))
            s += min(24, 14 * len(tokens & name))
        if trans and c.get("trans_type"):
            s += 3 if (c["trans_type"] == "manual") == (trans == "manual") else -8
        if battery and c.get("battery"):
            s += 8 if abs(c["battery"] - battery) <= 3 else -4
        if c.get("market"):
            s += 6 if (c["market"] in ("us", "both")) == north_american else 0
        out.append((max(0, min(100, s)), c))
    out.sort(key=lambda t: (-t[0], -(t[1].get("year_ref") or 0)))
    return out[:limit]


def same_model(catalogue: str, other: str) -> bool:
    a, b = _norm(catalogue), _norm(other)
    return bool(a) and (a == b or len(a) >= 2 and (a in b or b in a))


def online_model(brand: str, model: str | None) -> str | None:
    """NHTSA names some models by version (BMW 328i, Mercedes-Benz C300): the catalogue model they belong to."""
    if not model:
        return model
    if brand == "BMW":
        m = re.match(r"^M?(\d)\d\d", model)  # 328i, 740Li, M340i
        if m:
            return f"{m.group(1)} Series"
        m = re.match(r"^(X\d|Z\d|iX\d?|i\d)\b", model)
        if m:
            return m.group(1)
    if brand == "Mercedes-Benz":
        m = re.match(r"^(?:AMG\s+)?([A-Z]{1,3})\s?\d{2,3}", model)
        if m and m.group(1) in {"A", "B", "C", "E", "S", "G", "CLA", "CLS", "GLA", "GLB", "GLC", "GLE", "GLS", "SL", "SLK", "CLK", "ML", "GL"}:
            return {"ML": "GLE", "GL": "GLS"}.get(m.group(1), m.group(1) + ("-Class" if len(m.group(1)) == 1 else ""))
    return model


def models_for(cars: list[dict[str, Any]], brand: str, year: int | None) -> list[str]:
    """Models of the brand with versions for that year: to choose from when the VIN does not say the model."""
    ok = {c["model"] for c in cars if c["brand"] == brand and (not year or not c.get("year_from")
                                                                or c["year_from"] - 1 <= year <= (c.get("year_to") or max_year()) + 1)}
    return sorted(ok, key=str.lower)


# ---------------------------------------------------------------------------------------------------------------------
# Everything else the VIN says, character by character (ISO 3779 / 3780 and the US 49 CFR 565 layout).

REGION = [("ABC", "Африка"), ("HJKLMNPR", "Азія"), ("STUVWXYZ", "Європа"), ("12345", "Північна Америка"), ("67", "Океанія"),
          ("89", "Південна Америка")]


def region_of(v: str) -> str | None:
    return next((name for chars, name in REGION if v[:1] in chars), None)


def parts(v: str, d: dict[str, Any]) -> list[dict[str, str]]:
    """The VIN split into its sections, each with what it means for this car (what cannot be read is said so)."""
    out: list[dict[str, str]] = []
    small = v[2] == "9"
    maker = " / ".join(d["brands"]) or "невідомий виробник"
    out.append({"pos": "1", "code": v[0], "part": "wmi", "what": "Регіон", "text": region_of(v) or "невідомий"})
    out.append({"pos": "1–3", "code": v[:3], "part": "wmi", "what": "Виробник (WMI)",
                "text": maker + (f", завод у країні: {d['country']}" if d.get("country") else "")
                + (". Невеликий виробник (до 1000 авто на рік): його повний код — символи 12–14" if small else "")})
    known = []
    m, x = d.get("model"), d.get("descriptor") or {}
    if m:
        known.append(f"модель {m['brand']} {m['model']}" + (f" ({m['generation']})" if m.get("generation") else ""))
    elif x.get("models"):
        known.append("модель: " + " або ".join(f"{y['brand']} {y['model']}" for y in x["models"][:3]))
    e = x.get("engine") or {}
    if e.get("cc") or e.get("hp"):
        known.append("двигун " + ", ".join(t for t in (f"{e['cc'] / 1000:.1f} л".replace(".", ",") if e.get("cc") else "", f"{e['hp']} к.с." if e.get("hp") else "") if t))
    if x.get("body"):
        known.append("кузов " + str(x["body"]))
    out.append({"pos": "4–8", "code": v[3:8], "part": "vds", "what": "Опис авто (VDS)",
                "text": ("прочитано: " + "; ".join(known) + ". Решту (комплектацію, системи безпеки) кожен виробник кодує по-своєму")
                if known else "модель, кузов, двигун, системи безпеки — кожен виробник кодує по-своєму; для цього коду таблиць у нас немає"})
    cd = check_digit(v)
    out.append({"pos": "9", "code": v[8], "part": "check", "what": "Контрольний символ",
                "text": ("збігається з розрахунком" if cd == v[8] else f"розрахунок дає «{cd}»"
                         + (" — у VIN помилка" if d["north_american"] else "; виробники поза Північною Америкою його часто не рахують"))})
    y = d.get("model_year")
    if y:
        alt = y - 30 if y - 30 >= 1980 else None
        age = this_year() - y
        out.append({"pos": "10", "code": v[9], "part": "year", "what": "Модельний рік",
                    "text": f"{y}" + (f" (вік ≈ {age} р.)" if age > 0 else "") + (f"; той самий символ означав і {alt} рік — код повторюється кожні 30 років" if alt else "")})
    else:
        out.append({"pos": "10", "code": v[9], "part": "year", "what": "Модельний рік", "text": "у цьому VIN не закодовано (так роблять частина європейських виробників)"})
    out.append({"pos": "11", "code": v[10], "part": "plant", "what": "Завод", "text": "код складального заводу виробника" + (" (у Ford Європи тут рік)" if v[:3] in FORD_EU else "")})
    out.append({"pos": "12–17", "code": v[11:], "part": "serial", "what": "Серійний номер",
                "text": (f"код виробника {v[11:14]}, номер {v[14:]}" if small else "порядковий номер авто на заводі")})
    return out


# NHTSA vPIC fields worth showing, in groups: (field, label, kind). Values come in English; common ones are translated.
DETAIL_GROUPS: list[tuple[str, list[tuple[str, str, str]]]] = [
    ("Загальне", [("Manufacturer", "Виробник", ""), ("Series", "Серія", ""), ("Series2", "Серія (2)", ""), ("Trim", "Комплектація", ""), ("Trim2", "Комплектація (2)", ""),
                  ("VehicleType", "Тип", "type"), ("BodyClass", "Кузов", "body"), ("Doors", "Дверей", ""), ("Seats", "Місць", ""),
                  ("SeatRows", "Рядів сидінь", ""), ("SteeringLocation", "Кермо", "steer"), ("GVWR", "Повна маса", "gvwr"), ("GVWR_to", "Повна маса (до)", "gvwr"),
                  ("CabType", "Кабіна", ""), ("BedType", "Кузов пікапа", ""), ("BedLengthIN", "Довжина кузова пікапа", "in"),
                  ("Axles", "Осей", ""), ("Wheels", "Коліс", ""), ("TopSpeedMPH", "Макс. швидкість", "mph")]),
    ("Розміри й маса", [("CurbWeightLB", "Споряджена маса", "lb"), ("WheelBaseShort", "Колісна база", "in"), ("TrackWidth", "Колія", "in"),
                        ("WheelSizeFront", "Колеса спереду", "wheel"), ("WheelSizeRear", "Колеса ззаду", "wheel")]),
    ("Двигун і батарея", [("EngineModel", "Модель двигуна", ""), ("EngineConfiguration", "Компонування", "cfg"), ("EngineCylinders", "Циліндрів", ""),
                          ("DisplacementL", "Об’єм", "litre"), ("EngineHP", "Потужність", "hp"), ("EngineKW", "Потужність, кВт", ""),
                          ("EngineManufacturer", "Виробник двигуна", "title"), ("Turbo", "Турбонаддув", "yn"), ("EngineCycles", "Тактів", ""), ("CoolingType", "Охолодження", "cool"), ("FuelInjectionType", "Упорскування", ""), ("ValveTrainDesign", "ГРМ", ""),
                          ("FuelTypePrimary", "Паливо", "fuel"), ("FuelTypeSecondary", "Друге паливо", "fuel"),
                          ("ElectrificationLevel", "Електрифікація", "elec"), ("EVDriveUnit", "Електромотори", "motor"), ("BatteryKWh", "Батарея", "kwh"), ("BatteryType", "Тип батареї", ""),
                          ("ChargerLevel", "Зарядка", ""), ("ChargerPowerKW", "Потужність зарядки, кВт", ""), ("OtherEngineInfo", "Інше про двигун", "")]),
    ("Трансмісія", [("TransmissionStyle", "Коробка", "trans"), ("TransmissionSpeeds", "Передач", ""), ("DriveType", "Привід", "drive")]),
    ("Гальма", [("BrakeSystemType", "Гальмівна система", "brake"), ("BrakeSystemDesc", "Опис гальм", "")]),
    ("Пасивна безпека", [("AirBagLocFront", "Фронтальні подушки", "rows"), ("AirBagLocSide", "Бічні подушки", "rows"),
                         ("AirBagLocCurtain", "Шторки", "rows"), ("AirBagLocKnee", "Колінні подушки", "rows"),
                         ("AirBagLocSeatCushion", "Подушки в сидіннях", "rows"), ("SeatBeltsAll", "Ремені", "belt"),
                         ("Pretensioner", "Переднатягувачі", "yn"), ("OtherRestraintSystemInfo", "Інше", "")]),
    ("Активна безпека", [("ABS", "ABS", "opt"), ("ESC", "Система стабілізації (ESC)", "opt"), ("TractionControl", "Антибуксувальна", "opt"),
                         ("TPMS", "Датчики тиску в шинах", "tpms"), ("EDR", "Реєстратор подій (EDR)", "opt"),
                         ("CAN_AACN", "Автовиклик допомоги після аварії", "opt"), ("AutoReverseSystem", "Захист від затискання вікнами", "opt"),
                         ("SAEAutomationLevel", "Рівень автоматизації (SAE)", ""), ("ActiveSafetySysNote", "Примітка про системи безпеки", "")]),
    ("Асистенти водія", [("ForwardCollisionWarning", "Попередження про зіткнення", "opt"), ("CIB", "Автоматичне гальмування", "opt"),
                         ("PedestrianAutomaticEmergencyBraking", "Гальмування перед пішоходом", "opt"), ("DynamicBrakeSupport", "Підсилення гальмування", "opt"),
                         ("LaneDepartureWarning", "Попередження про виїзд зі смуги", "opt"), ("LaneKeepSystem", "Утримання в смузі", "opt"),
                         ("LaneCenteringAssistance", "Центрування в смузі", "opt"), ("AdaptiveCruiseControl", "Адаптивний круїз", "opt"),
                         ("BlindSpotMon", "Контроль сліпих зон", "opt"), ("BlindSpotIntervention", "Втручання при сліпій зоні", "opt"),
                         ("RearCrossTrafficAlert", "Попередження при виїзді заднім ходом", "opt"), ("RearAutomaticEmergencyBraking", "Автогальмування заднім ходом", "opt"),
                         ("RearVisibilitySystem", "Камера заднього виду", "opt"), ("ParkAssist", "Паркувальний асистент", "opt"),
                         ("AdaptiveDrivingBeam", "Адаптивне дальнє світло", "opt"), ("SemiautomaticHeadlampBeamSwitching", "Автоперемикання дальнього", "opt"),
                         ("DaytimeRunningLight", "Денні ходові вогні", "opt"), ("LowerBeamHeadlampLightSource", "Ближнє світло", "lamp"), ("KeylessIgnition", "Безключовий запуск", "opt"),
                         ("AutomaticPedestrianAlertingSound", "Звук для пішоходів (електро)", "opt")]),
    ("Мультимедіа", [("EntertainmentSystem", "Аудіосистема", "")]),
    ("Завод", [("PlantCompanyName", "Компанія", ""), ("PlantCity", "Місто", "title"), ("PlantState", "Штат / регіон", "title"),
               ("PlantCountry", "Країна", "country")]),
]
OPT = {"standard": "стандарт", "optional": "опція", "yes": "так", "no": "ні"}
VAL = {
    "type": {"passenger car": "легковий", "multipurpose passenger vehicle (mpv)": "позашляховик / кросовер / мінівен", "truck": "вантажний (пікап)",
             "bus": "автобус", "motorcycle": "мотоцикл", "incomplete vehicle": "шасі (некомплектний)"},
    "body": {"sedan/saloon": "седан", "hatchback/liftback/notchback": "хетчбек / ліфтбек", "sport utility vehicle (suv)/multi-purpose vehicle (mpv)": "позашляховик / кросовер",
             "sport utility vehicle [suv]/multipurpose vehicle [mpv]": "позашляховик / кросовер",
             "crossover utility vehicle (cuv)": "кросовер", "coupe": "купе", "convertible/cabriolet": "кабріолет", "wagon": "універсал",
             "minivan": "мінівен", "pickup": "пікап", "van": "фургон", "cargo van": "вантажний фургон"},
    "steer": {"left-hand drive (lhd)": "ліве", "right-hand drive (rhd)": "праве"},
    "fuel": {"gasoline": "бензин", "diesel": "дизель", "electric": "електрика", "flexible fuel vehicle (ffv)": "бензин / етанол (FFV)",
             "compressed natural gas (cng)": "метан (CNG)", "liquefied petroleum gas (propane or lpg)": "пропан (LPG)", "hydrogen": "водень"},
    "elec": {"bev (battery electric vehicle)": "електромобіль (BEV)", "phev (plug-in hybrid electric vehicle)": "плагін-гібрид (PHEV)",
             "strong hev (hybrid electric vehicle)": "повний гібрид (HEV)", "mild hev (hybrid electric vehicle)": "м’який гібрид (MHEV)",
             "fcev (fuel cell electric vehicle)": "водневий (FCEV)"},
    "trans": {"automatic": "автомат", "manual/standard": "механіка", "continuously variable transmission (cvt)": "варіатор (CVT)",
              "dual-clutch transmission (dct)": "робот із двома зчепленнями (DCT)", "automated manual transmission (amt)": "робот (AMT)",
              "electronic continuously variable (e-cvt)": "електроваріатор (e-CVT)"},
    "drive": {"fwd/front-wheel drive": "передній", "rwd/rear-wheel drive": "задній", "awd/all-wheel drive": "повний (AWD)",
              "4wd/4-wheel drive/4x4": "повний (4×4)", "4x2": "один міст (4×2)"},
    "cfg": {"in-line": "рядний", "v-shaped": "V-подібний", "horizontally opposed (boxer)": "опозитний (боксер)", "w-shaped": "W-подібний", "rotary": "роторний"},
    "tpms": {"direct": "прямий (датчики в колесах)", "indirect": "непрямий (через ABS)"},
    "belt": {"manual": "звичайні", "automatic": "автоматичні"},
    "cool": {"water": "рідинне", "air": "повітряне"},
    "motor": {"single motor": "один", "dual motor": "два (передній і задній)", "triple motor": "три", "quad motor": "чотири"},
    "lamp": {"led": "світлодіодне (LED)", "halogen": "галогенне", "hid": "ксенон (HID)", "halogen, led": "галогенне / LED", "led, halogen": "LED / галогенне"},
    "brake": {"hydraulic": "гідравлічна", "air": "пневматична", "electric": "електрична"},
}
ROWS_UA = [("1st and 2nd Rows", "1-й і 2-й ряди"), ("All Rows", "усі ряди"), ("1st Row", "1-й ряд"), ("2nd Row", "2-й ряд"), ("3rd Row", "3-й ряд"),
           ("Driver and Passenger", "водій і пасажир"), ("Driver Seat Only", "лише водій"), ("Passenger Seat Only", "лише пасажир")]
SKIP = {"", "not applicable", "unknown", "0"}
PLANT_COUNTRY = {"united states (usa)": "США", "canada": "Канада", "mexico": "Мексика", "japan": "Японія", "germany": "Німеччина",
                 "south korea": "Корея", "korea": "Корея", "republic of korea": "Корея", "china": "Китай", "united kingdom (uk)": "Велика Британія",
                 "france": "Франція", "italy": "Італія", "spain": "Іспанія", "sweden": "Швеція", "belgium": "Бельгія", "austria": "Австрія",
                 "hungary": "Угорщина", "czech republic": "Чехія", "czechia": "Чехія", "slovakia": "Словаччина", "poland": "Польща",
                 "brazil": "Бразилія", "india": "Індія", "thailand": "Таїланд", "turkey": "Туреччина", "south africa": "ПАР", "portugal": "Португалія",
                 "netherlands": "Нідерланди", "finland": "Фінляндія", "slovenia": "Словенія", "romania": "Румунія", "argentina": "Аргентина"}


def _val(raw: str, kind: str) -> str | None:
    x = (raw or "").strip()
    low = x.lower()
    if low in SKIP:
        return None
    n = _num(x)
    if kind == "opt" or kind == "yn":
        return OPT.get(low, x)
    if kind in VAL:
        return VAL[kind].get(low, x)
    if kind == "lb" and n:
        return f"{round(n * 0.4536):,} кг".replace(",", " ")
    if kind == "in" and n:
        return f"{round(n * 25.4):,} мм".replace(",", " ")
    if kind == "mph" and n:
        return f"{round(n * 1.609)} км/год"
    if kind == "wheel" and n:
        return f"R{n:g}"
    if kind == "litre" and n:
        return f"{n:.1f} л".replace(".", ",")
    if kind == "hp" and n:
        return f"{round(n)} к.с."
    if kind == "kwh" and n:
        return f"{n:g} кВт·год".replace(".", ",")
    if kind == "rows":
        for en, ua in ROWS_UA:
            x = x.replace(en, ua)
        return x.replace("(", "(").replace(";", ";")
    if kind == "country":
        return PLANT_COUNTRY.get(low, x.title() if x.isupper() else x)
    if kind == "title":
        return x.title() if x.isupper() else x
    if kind == "gvwr":  # "Class 1C: 4,001 - 5,000 lb (1,814 - 2,268 kg)" → "1 814–2 268 кг (клас 1C)"
        m = re.search(r"Class (\w+):.*\(([\d,]+)\s*-\s*([\d,]+)\s*kg\)", x)
        if m:
            return f"{m.group(2).replace(',', ' ')}–{m.group(3).replace(',', ' ')} кг (клас {m.group(1)})"
        m = re.search(r"Class (\w+):.*\(([\d,]+)\s*kg\)", x)
        return f"до {m.group(2).replace(',', ' ')} кг (клас {m.group(1)})" if m else x
    return x


def details(r: dict[str, Any]) -> list[dict[str, Any]]:
    """vPIC's answer as groups of label → value in Ukrainian; empty groups are left out."""
    out = []
    for group, fields in DETAIL_GROUPS:
        rows = []
        for key, label, kind in fields:
            v = _val(str(r.get(key) or ""), kind)
            if v:
                rows.append({"label": label, "value": v})
        if group == "Двигун і батарея" and not r.get("DisplacementL") and _num(r.get("DisplacementCC")):
            rows.insert(0, {"label": "Об’єм", "value": f"{_num(r.get('DisplacementCC')):.0f} см³"})
        if rows:
            out.append({"group": group, "rows": rows})
    note = (r.get("Note") or "").strip()
    if note:
        out.append({"group": "Примітка NHTSA", "rows": [{"label": "", "value": note}]})
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The model's record in the US for that model year: recalls, owners' complaints and NHTSA star ratings (api.nhtsa.gov).

COMPONENT_UA = {"AIR BAGS": "подушки безпеки", "ELECTRICAL SYSTEM": "електрика", "ENGINE": "двигун", "ENGINE AND ENGINE COOLING": "двигун і охолодження",
                "POWER TRAIN": "трансмісія", "STEERING": "кермо", "SERVICE BRAKES": "гальма", "SERVICE BRAKES, HYDRAULIC": "гальма",
                "SUSPENSION": "підвіска", "FUEL SYSTEM": "паливна система", "FUEL SYSTEM, GASOLINE": "паливна система", "FUEL SYSTEM, DIESEL": "паливна система",
                "STRUCTURE": "кузов", "SEAT BELTS": "ремені", "SEATS": "сидіння", "TIRES": "шини", "WHEELS": "колеса", "VISIBILITY": "оглядовість",
                "EXTERIOR LIGHTING": "зовнішнє світло", "BACK OVER PREVENTION": "камера / задній хід", "FORWARD COLLISION AVOIDANCE": "автогальмування",
                "LANE DEPARTURE": "утримання смуги", "VEHICLE SPEED CONTROL": "круїз / дросель", "LATCHES/LOCKS/LINKAGES": "замки",
                "EQUIPMENT": "обладнання", "UNKNOWN OR OTHER": "інше", "HYBRID PROPULSION SYSTEM": "гібридна установка",
                "ELECTRONIC STABILITY CONTROL (ESC)": "ESC", "PARKING BRAKE": "стоянкове гальмо", "CHILD SEAT": "дитяче крісло"}
HISTORY_URL = "https://api.nhtsa.gov"
_HCACHE: dict[str, Any] = {}


def component_ua(c: str, several: bool = True) -> str:
    """'ELECTRICAL SYSTEM:ADAS:SOFTWARE' → 'електрика'. Complaints list several components separated by a bare comma
    ('AIR BAGS,SERVICE BRAKES, HYDRAULIC'); a comma followed by a space belongs to the name itself."""
    names = []
    for part in (re.split(r",(?! )", c or "") if several else [c or ""]):
        top = part.strip().split(":")[0].strip().upper()
        if top:
            ua = COMPONENT_UA.get(top, top.capitalize())
            if ua not in names:
                names.append(ua)
    return ", ".join(names)


def _get_json(path: str, timeout: float) -> Any:
    if path in _HCACHE:
        return _HCACHE[path]
    try:
        with urllib.request.urlopen(HISTORY_URL + path, timeout=timeout) as r:  # noqa: S310 (fixed https host)
            data = json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 — the report goes on without this part
        return None
    if len(_HCACHE) > 3000:
        _HCACHE.clear()
    _HCACHE[path] = data
    return data


def _date(s: str) -> str | None:
    """NHTSA dates come as DD/MM/YYYY or ISO."""
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", s or "")
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return (s or "")[:10] or None


def parse_recalls(data: Any) -> list[dict[str, Any]]:
    out = []
    for x in (data or {}).get("results", []) or []:
        out.append({"campaign": x.get("NHTSACampaignNumber"), "date": _date(x.get("ReportReceivedDate") or ""),
                    "component": component_ua(x.get("Component") or "", several=False), "component_en": x.get("Component"),
                    "summary": x.get("Summary"), "consequence": x.get("Consequence"), "remedy": x.get("Remedy"),
                    "ota": str(x.get("overTheAirUpdate")).lower() == "true", "park_it": str(x.get("parkIt")).lower() == "true",
                    "park_outside": str(x.get("parkOutSide")).lower() == "true"})
    out.sort(key=lambda x: x["date"] or "", reverse=True)
    return out


def parse_complaints(data: Any) -> dict[str, Any] | None:
    if not data or "results" not in data:
        return None
    res = data.get("results") or []
    by: dict[str, int] = {}
    crash = fire = injured = 0
    for x in res:
        for c in {component_ua(p, several=False) for p in re.split(r",(?! )", x.get("components") or "") if p.strip()}:
            by[c] = by.get(c, 0) + 1
        crash += bool(x.get("crash"))
        fire += bool(x.get("fire"))
        injured += int(x.get("numberOfInjuries") or 0)
    top = sorted(by.items(), key=lambda t: -t[1])[:6]
    return {"count": len(res), "top": [{"component": k, "count": n} for k, n in top], "crashes": crash, "fires": fire, "injuries": injured}


def _stars(x: Any) -> int | None:
    n = _num(x)
    return int(n) if n else None


def parse_rating(r: dict[str, Any]) -> dict[str, Any]:
    return {"vehicle": r.get("VehicleDescription"), "overall": _stars(r.get("OverallRating")), "front": _stars(r.get("OverallFrontCrashRating")),
            "side": _stars(r.get("OverallSideCrashRating")), "rollover": _stars(r.get("RolloverRating")),
            "rollover_risk": _num(r.get("RolloverPossibility"))}


def history(make: str, model: str, year: int, timeout: float = 8.0) -> dict[str, Any]:
    """Recalls, complaints and star ratings NHTSA has for this make, model and model year (US-market cars)."""
    q = urllib.parse.urlencode({"make": make, "model": model, "modelYear": year})
    m, mo = urllib.parse.quote(make), urllib.parse.quote(model)
    with ThreadPoolExecutor(3) as ex:
        rec = ex.submit(_get_json, f"/recalls/recallsByVehicle?{q}", timeout)
        com = ex.submit(_get_json, f"/complaints/complaintsByVehicle?{q}", timeout)
        rat = ex.submit(_get_json, f"/SafetyRatings/modelyear/{year}/make/{m}/model/{mo}", timeout)
        rec_d, com_d, rat_d = rec.result(), com.result(), rat.result()
        ids = [x.get("VehicleId") for x in (rat_d or {}).get("Results", [])[:3] if x.get("VehicleId")]
        rated = list(ex.map(lambda i: _get_json(f"/SafetyRatings/VehicleId/{i}", timeout), ids))
    ratings = [parse_rating((x or {}).get("Results", [{}])[0]) for x in rated if x and x.get("Results")]
    return {"make": make, "model": model, "year": year, "reachable": rec_d is not None or com_d is not None,
            "recalls": parse_recalls(rec_d) if rec_d is not None else None, "complaints": parse_complaints(com_d),
            "ratings": [x for x in ratings if x["overall"] or x["front"] or x["side"] or x["rollover"]]}

