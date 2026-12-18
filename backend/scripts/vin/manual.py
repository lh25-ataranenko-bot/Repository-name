"""VIN descriptor tables the Wikibooks pages do not have: European and other non-North-American formats.

Each section: the page (brand group in build_vds.GROUP), positions, fields (m = model, e = engine, b = body,
d = drive), scope (intl = VINs not in the North American format) and code -> description(s).  The descriptions
are parsed like the Wikibooks ones, so they name catalogue models and model years.
"""

SECTIONS = [
    {   # Nissan outside North America: positions 7–9 are the chassis code (SJNFAAJ10U… = Qashqai J10).
        "page": "Nissan", "src": "Nissan (international): chassis code", "pos": [7, 9], "f": "m", "scope": "intl",
        "codes": {
            "J10": "Qashqai (J10) 2006-2013", "J11": "Qashqai (J11) 2013-2021", "J12": "Qashqai (J12) 2021-",
            "T30": "X-Trail (T30) 2001-2007", "T31": "X-Trail (T31) 2007-2014", "T32": "X-Trail (T32) 2014-2022",
            "T33": "X-Trail (T33) 2022-", "F15": "Juke (F15) 2010-2019", "F16": "Juke (F16) 2019-",
            "K11": "Micra (K11) 1992-2002", "K12": "Micra (K12) 2002-2010", "K13": "Micra (K13) 2010-2017",
            "K14": "Micra (K14) 2017-2023", "N15": "Almera (N15) 1995-2000", "N16": "Almera (N16) 2000-2006",
            "V10": "Almera Tino (V10) 2000-2006", "P11": "Primera (P11) 1996-2002", "P12": "Primera (P12) 2002-2008",
            "C11": "Tiida (C11) 2004-2012", "C12": "Tiida (C12) 2011-2016", "C13": "Pulsar (C13) 2014-2018",
            "E11": "Note (E11) 2005-2013", "E12": "Note (E12) 2012-2020", "E13": "Note (E13) 2020-",
            "ZE0": "Leaf (ZE0) 2010-2017", "AZE": "Leaf (AZE0) 2013-2017", "ZE1": "Leaf (ZE1) 2017-",
            "FE0": "Ariya (FE0) 2022-", "R51": "Pathfinder (R51) 2005-2014", "R52": "Pathfinder (R52) 2013-2020",
            "D40": "Navara (D40) 2005-2015", "D23": "Navara (D23) 2014-", "D22": "Navara (D22) 1997-2005",
            "Y61": "Patrol (Y61) 1997-2010", "Y62": "Patrol (Y62) 2010-", "Z50": "Murano (Z50) 2002-2008",
            "Z51": "Murano (Z51) 2008-2014", "Z52": "Murano (Z52) 2014-", "Z33": "350Z (Z33) 2002-2009",
            "Z34": "370Z (Z34) 2009-2020", "R35": "GT-R (R35) 2007-", "J31": "Teana (J31) 2003-2008",
            "J32": "Teana (J32) 2008-2013", "L33": "Teana (L33) 2013-2020", "M20": "NV200 (M20) 2009-",
            "Z12": "Cube (Z12) 2008-2019", "R20": "Terrano (R20) 1993-2006", "B17": "Sentra (B17) 2012-2019",
            "L34": "Altima (L34) 2018-",         },
    },
    {   # Mitsubishi outside North America: positions 6–7 start the chassis code (JMBXLCW5W… = Outlander CW5W).
        "page": "Mitsubishi", "src": "Mitsubishi (international): chassis code", "pos": [6, 7], "f": "m", "scope": "intl",
        "codes": {
            "CU": "Outlander 2001-2006", "CW": "Outlander 2006-2012", "GF": "Outlander 2012-2021",
            "GG": "Outlander PHEV 2013-2021", "GN": "Outlander 2021-", "GA": "ASX 2010-2023",
            "GK": "Eclipse Cross 2017-", "CS": "Lancer 2003-2008", "CY": "Lancer 2007-2017", "CX": "Lancer 2007-2017",
            "V2": "Pajero 1991-2000", "V4": "Pajero 1991-2000", "V6": "Pajero 1999-2006", "V7": "Pajero 1999-2006",
            "V8": "Pajero 2006-2021", "V9": "Pajero 2006-2021", "K9": "Pajero Sport 1996-2008",
            "KH": "Pajero Sport 2008-2015", "KG": "Pajero Sport 2008-2015", "KS": "Pajero Sport 2015-",
            "KR": "Pajero Sport 2015-", "KA": "L200 2005-2015", "KB": "L200 2005-2015", "KJ": "L200 2015-",
            "KK": "L200 2015-", "KL": "L200 2015-", "K7": "L200 1996-2006", "Z3": "Colt 2004-2012",
            "A0": "Space Star 2012-", "NA": "Grandis 2003-2011", "HA": "i-MiEV 2009-2021", "H6": "Pajero Pinin 1998-2006",
            "DA": "Carisma 1995-2004", "EA": "Galant 1996-2003", "N8": "Space Wagon 1997-2004", "N9": "Space Wagon 1997-2004",
        },
    },
    {   # Renault: position 4 is the body, position 5 the project letter (VF1BM… = Megane II hatchback).
        "page": "Renault", "src": "Renault: project code", "pos": [5, 5], "f": "m", "scope": "intl", "wmi": ["VF1", "VF2", "VF6", "VF8", "VS5", "X7L", "93Y", "8A1", "KNM", "UU1", "UU2", "UU3", "VGA", "X7M"],
        "codes": {
            "A": ["Renault Megane 1995-2002"], "B": ["Renault Clio 1998-2012"], "C": ["Renault Kangoo 1997-2009"],
            "E": ["Renault Espace 1996-2002", "Renault Avantime 2001-2003"], "G": ["Renault Laguna 2001-2007"],
            "J": ["Renault Vel Satis 2002-2009"], "K": ["Renault Espace 2002-2015"], "M": ["Renault Megane 2002-2009", "Renault Scenic 2003-2009"],
            "N": ["Renault Twingo 2007-2014"], "P": ["Renault Modus 2004-2012"], "R": ["Renault Clio 2005-2014"],
            "T": ["Renault Laguna 2007-2015"], "W": ["Renault Kangoo 2008-2021"], "Y": ["Renault Koleos 2008-2016"],
            "Z": ["Renault Megane 2008-2016", "Renault Scenic 2009-2016", "Renault Fluence 2009-2016"],
            "H": ["Renault Clio 2012-2019", "Renault Captur 2013-2019"], "U": ["Renault Laguna 1993-2001"],
            "S": ["Dacia Logan 2004-", "Dacia Sandero 2008-", "Dacia Duster 2010-2018", "Dacia Lodgy 2012-2022", "Dacia Dokker 2012-2021"],
        },
    },
    {   # Renault/Dacia: position 4 is the body (VF1BM… = 5-door hatchback, VF1JM… = MPV).
        "page": "Renault", "src": "Renault/Dacia: body", "pos": [4, 4], "f": "b", "scope": "intl", "wmi": ["VF1", "VF2", "VF6", "VF8", "VS5", "X7L", "UU1", "UU2", "UU3", "VGA"],
        "codes": {"B": "5-door hatchback", "C": "3-door hatchback", "D": "coupe", "E": "cabrio", "F": "panel van",
                  "J": "MPV", "K": "estate", "L": "sedan", "S": "estate"},
    },
    {   # Dacia: position 4 tells the model inside the "S" family (UU1HS… = Duster, UU1LS… = Logan).
        "page": "Renault", "src": "Dacia: body/model", "pos": [4, 5], "f": "mb", "scope": "intl", "wmi": ["UU1", "UU2", "UU3", "VGA"],
        "codes": {
            "LS": "Dacia Logan 2004-2012 sedan", "KS": "Dacia Logan 2006-2013 MCV wagon", "BS": "Dacia Sandero 2008-2012 hatch",
            "HS": "Dacia Duster 2010-2018 crossover", "HM": "Dacia Duster 2018-2024 crossover", "JS": "Dacia Lodgy 2012-2022 minivan",
            "FS": "Dacia Dokker 2012-2021 van", "4S": "Dacia Logan 2012-2020 sedan", "5S": "Dacia Sandero 2012-2020 hatch",
            "8S": "Dacia Logan 2013-2020 MCV wagon", "DJ": "Dacia Sandero 2020- hatch",
            "BJ": "Dacia Spring 2021- hatch",
        },
    },
    {   # Renault 2014+ CMF platforms: positions 4–6 (VF1RFB… = Megane IV).
        "page": "Renault", "src": "Renault: CMF project code", "pos": [4, 6], "f": "m", "scope": "intl", "wmi": ["VF1", "VF2", "VF8", "VS5", "X7L"],
        "codes": {
            "RFB": "Renault Megane 2015-2023", "RFA": "Renault Scenic 2016-2022", "RFC": "Renault Espace 2015-2023",
            "RFD": "Renault Talisman 2015-2022", "RFE": "Renault Kadjar 2015-2022", "RJA": "Renault Clio 2019-",
            "RJB": "Renault Captur 2019-", "RJF": "Renault Arkana 2019-", "RCB": "Renault Megane E-Tech 2022-",
            "RHN": "Renault Austral 2022-", "AG0": "Renault Zoe 2012-2024", "BJA": "Renault 5 2024-",
        },
    },
    {   # Peugeot / Citroën / DS: positions 4–5 are the model code (VF33C… = 307, VF7LC… = C4).
        "page": "PSA", "src": "Peugeot/Citroën: model code", "pos": [4, 5], "f": "m", "scope": "intl",
        "wmi": ["VF3", "VF7", "VR3", "VR7", "VR1", "VS8", "VYF", "VXK", "8AD", "8AC", "935", "936", "LDC", "Z8T", "VF4", "VF8"],
        "codes": {
            "2A": "Peugeot 206 1998-2012", "2B": "Peugeot 206 1998-2012", "2C": "Peugeot 206 1998-2012", "2E": "Peugeot 206 1998-2012",
            "2K": "Peugeot 206 1998-2012", "2H": "Peugeot 206 1998-2012", "3A": "Peugeot 307 2001-2008", "3B": "Peugeot 307 2001-2008",
            "3C": "Peugeot 307 2001-2008", "3E": "Peugeot 307 2001-2008", "3H": "Peugeot 307 2001-2008", "3D": "Peugeot 307 2001-2008",
            "4A": "Peugeot 308 2007-2013", "4C": "Peugeot 308 2007-2013", "4E": "Peugeot 308 2007-2013", "4H": "Peugeot 308 2007-2013",
            "LB": "Peugeot 308 2013-2021", "LC": "Peugeot 308 2013-2021", "LP": "Peugeot 308 2013-2021", "LR": "Peugeot 308 2013-2021",
            "6D": "Peugeot 407 2004-2011", "6E": "Peugeot 407 2004-2011", "6C": "Peugeot 407 2004-2011",
            "8D": "Peugeot 508 2010-2018", "8E": "Peugeot 508 2010-2018", "WA": "Peugeot 207 2006-2014", "WC": "Peugeot 207 2006-2014",
            "WE": "Peugeot 207 2006-2014", "WK": "Peugeot 207 2006-2014", "CA": "Peugeot 208 2012-2019", "CC": "Peugeot 208 2012-2019",
            "CU": "Peugeot 2008 2013-2019", "0U": "Peugeot 3008 2009-2016", "0E": "Peugeot 5008 2009-2017",
            "MC": "Peugeot 3008 2016-2023", "M4": "Peugeot 3008 2016-2023", "MJ": "Peugeot 5008 2017-2024",
            "DD": ["Peugeot 301 2012-", "Citroen C-Elysee 2012-"], "8A": "Peugeot 406 1995-2004", "8B": "Peugeot 406 1995-2004",
            "8C": "Peugeot 406 1995-2004", "N3": "Peugeot 306 1993-2002",
            "LA": "Citroen C4 2004-2010", "NC": "Citroen C4 2010-2018", "NR": "Citroen C4 2010-2018",
            "DC": "Citroen C5 2000-2008", "DE": "Citroen C5 2000-2008", "RD": "Citroen C5 2008-2017", "RW": "Citroen C5 2008-2017",
            "RE": "Citroen C5 2008-2017", "FC": "Citroen C3 2002-2009", "SC": "Citroen C3 2009-2016", "UA": "Citroen C4 Picasso 2006-2013",
            "UD": "Citroen C4 Picasso 2006-2013", "N6": "Citroen Xsara 1997-2006",
            "N7": "Citroen Xsara 1997-2006",         },
    },
    {   # Opel since 2009: position 4 is the model (W0LPD… = Astra J).
        "page": "Opel", "src": "Opel 2009-: model", "pos": [4, 4], "f": "m", "scope": "intl", "wmi": ["W0L", "W0V", "W0S"],
        "codes": {
            "F": "Agila 2008-2014", "G": "Insignia 2008-", "J": "Mokka 2012-2019", "L": "Antara 2006-2015",
            "M": "Movano 2010-", "P": ["Astra 2009-2015", "Zafira 2011-2019"], "R": "Astra 2011-2018", "S": "Meriva 2010-2017",
            "V": "Combo 2011-2018", "W": "Cascada 2013-2019", "B": "Astra 2015-2021", "D": "Corsa 2006-2014",
        },
    },
    {   # Opel before 2009: W0L0 + position 5 = platform (W0L0AHL… = Astra H, W0L0TGF… = Astra G).
        "page": "Opel", "src": "Opel -2009: platform", "pos": [5, 5], "f": "m", "scope": "intl", "wmi": ["W0L", "VSX", "W0V"],
        "codes": {
            "A": ["Astra 2004-2014", "Zafira 2005-2014"], "T": ["Astra 1998-2009", "Zafira 1999-2005"],
            "Z": ["Vectra 2002-2008", "Signum 2003-2008"], "J": "Vectra 1995-2002", "X": ["Corsa 2000-2006", "Meriva 2003-2010"],
            "S": "Corsa 2006-2014",
        },
    },
]
