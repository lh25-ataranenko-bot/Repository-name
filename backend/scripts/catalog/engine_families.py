"""Fills the engine code of catalogue entries from a table of well-known engine families.

    python3 engine_families.py ../../app/seed/cars.json [--dry]

A rule matches on brand, fuel, displacement (cm³), power (hp), the first year of the entry and, where the same
displacement had both, whether the engine is turbocharged (petrol: more than 115 Nm per litre). An entry gets a
code only when every rule that matches it names the same family; anything ambiguous is left empty, and codes an
editor or an earlier import already set are never changed. The codes name the engine family (e.g. «EA888»), not
the exact letter code of one market version.
"""
import json
import re
import sys
from collections import Counter

VAG = ("Volkswagen", "Skoda", "Audi", "Seat", "Cupra")
BMW = ("BMW",)
MB = ("Mercedes-Benz",)
TOY = ("Toyota", "Lexus")
REN = ("Renault", "Dacia")
NIS = ("Nissan", "Infiniti")
HK = ("Hyundai", "Kia")
PSA = ("Peugeot", "Citroen", "DS")
FORD = ("Ford",)

# (brands, fuel: p/d/h, cc range, hp range, first-year range, turbo: T/N/None, code, model regex — or "manual|auto"
# to require a manual or torque-converter gearbox — or None)
R = [
    # Volkswagen group, diesel
    (VAG, "d", (1890, 1900), (60, 75), (1995, 2010), None, "1.9 SDI (EA188)", None),
    (VAG, "d", (1890, 1900), (88, 160), (1996, 2010), None, "1.9 TDI (EA188)", None),
    (VAG, "d", (1960, 1970), (136, 170), (2003, 2007), None, "2.0 TDI PD (EA188)", None),
    (VAG, "d", (1960, 1970), (110, 177), (2009, 2011), None, "EA189", None),
    (VAG, "d", (1960, 1970), (110, 245), (2013, 2027), None, "EA288", None),
    (VAG, "d", (1590, 1600), (75, 120), (2009, 2011), None, "EA189", None),
    (VAG, "d", (1590, 1600), (90, 120), (2013, 2027), None, "EA288", None),
    (VAG, "d", (1195, 1200), (75, 75), (2009, 2014), None, "EA189", None),
    (VAG, "d", (2960, 2970), (204, 240), (2004, 2010), None, "3.0 TDI V6 (EA896)", None),
    (VAG, "d", (2960, 2970), (204, 350), (2011, 2027), None, "3.0 TDI V6 (EA897)", None),
    # Volkswagen group, petrol
    (VAG, "p", (1385, 1400), (122, 185), (2006, 2011), "T", "1.4 TSI (EA111)", None),
    (VAG, "p", (1385, 1400), (122, 150), (2013, 2027), "T", "1.4 TSI (EA211)", None),
    (VAG, "p", (1195, 1200), (85, 105), (2009, 2011), "T", "1.2 TSI (EA111)", None),
    (VAG, "p", (1195, 1200), (85, 110), (2013, 2027), "T", "1.2 TSI (EA211)", None),
    (VAG, "p", (995, 1000), (90, 116), (2014, 2027), "T", "1.0 TSI (EA211)", None),
    (VAG, "p", (1495, 1500), (130, 150), (2017, 2027), "T", "1.5 TSI (EA211 evo)", None),
    (VAG, "p", (1775, 1785), (150, 225), (1995, 2006), "T", "1.8T 20V (EA113)", None),
    (VAG, "p", (1795, 1800), (152, 180), (2007, 2027), "T", "1.8 TSI (EA888)", None),
    (VAG, "p", (1980, 1990), (170, 265), (2004, 2007), "T", "2.0 TFSI (EA113)", None),
    (VAG, "p", (1980, 1990), (170, 264), (2008, 2027), "T", "2.0 TSI (EA888)", None),
    (VAG, "p", (1980, 1990), (273, 333), (2013, 2027), "T", "2.0 TSI (EA888)", None),
    (VAG, "p", (1980, 1990), (145, 150), (2003, 2009), "N", "2.0 FSI (EA113)", None),
    (VAG, "p", (1590, 1600), (100, 102), (1996, 2013), "N", "1.6 8V (EA113)", None),
    (VAG, "p", (1590, 1600), (105, 115), (2015, 2027), "N", "1.6 MPI (EA211)", None),
    (VAG, "p", (2790, 2800), (174, 204), (1992, 2006), None, "VR6 (EA390)", None),
    (VAG, "p", (3185, 3195), (220, 250), (2002, 2010), None, "VR6 (EA390)", None),
    (VAG, "p", (3595, 3600), (260, 300), (2005, 2027), None, "VR6 (EA390)", None),
    (VAG, "p", (4160, 4175), (300, 450), (1999, 2015), None, "4.2 V8 (EA824)", None),
    (VAG, "p", (2990, 3000), (272, 354), (2008, 2015), "T", "3.0 TFSI V6 (EA837)", None),
    (VAG, "p", (2990, 3000), (340, 450), (2017, 2027), "T", "3.0 TFSI V6 (EA839)", None),
    (VAG, "p", (2475, 2485), (340, 400), (2009, 2027), "T", "2.5 TFSI R5 (EA855)", None),
    # BMW, petrol
    (BMW, "p", (2970, 2980), (225, 235), (2000, 2006), None, "M54B30", None),
    (BMW, "p", (2490, 2500), (186, 192), (2000, 2006), None, "M54B25", None),
    (BMW, "p", (2990, 3000), (218, 272), (2004, 2011), "N", "N52/N53", None),
    (BMW, "p", (2490, 2500), (177, 218), (2005, 2011), "N", "N52B25", None),
    (BMW, "p", (2975, 3000), (300, 340), (2006, 2009), "T", "N54", None),
    (BMW, "p", (2975, 3000), (300, 370), (2010, 2016), "T", "N55", None),
    (BMW, "p", (2990, 3000), (326, 387), (2016, 2027), "T", "B58", None),
    (BMW, "p", (1990, 2000), (136, 170), (2004, 2011), "N", "N46/N43", None),
    (BMW, "p", (1995, 2000), (156, 245), (2011, 2014), "T", "N20", None),
    (BMW, "p", (1995, 2000), (156, 306), (2016, 2027), "T", "B48", None),
    (BMW, "p", (4390, 4400), (286, 286), (1996, 2001), "N", "M62", None),
    (BMW, "p", (4390, 4400), (300, 370), (2002, 2010), "N", "N62", None),
    (BMW, "p", (4390, 4400), (400, 530), (2008, 2027), "T", "N63", None),
    (BMW, "p", (4390, 4400), (555, 635), (2009, 2027), "T", "S63", None),
    (BMW, "p", (4795, 4800), (355, 367), (2005, 2010), "N", "N62B48", None),
    # BMW, diesel
    (BMW, "d", (1950, 2000), (115, 163), (1998, 2006), None, "M47", None),
    (BMW, "d", (1990, 2000), (116, 218), (2007, 2013), None, "N47", None),
    (BMW, "d", (1990, 2000), (116, 231), (2015, 2027), None, "B47", None),
    (BMW, "d", (2920, 3000), (184, 286), (1998, 2007), None, "M57", None),
    (BMW, "d", (2990, 3000), (204, 381), (2009, 2015), None, "N57", None),
    (BMW, "d", (2990, 3000), (249, 400), (2017, 2027), None, "B57", None),
    (BMW, "d", (1495, 1500), (95, 116), (2014, 2027), None, "B37", None),
    (BMW, "d", (1590, 1600), (95, 116), (2010, 2015), None, "N47D16", None),
    # Mini
    (("Mini",), "p", (1595, 1600), (90, 211), (2006, 2014), None, "Prince (N12/N14/N16/N18)", None),
    (("Mini",), "p", (1595, 1600), (90, 163), (2001, 2006), None, "Tritec", None),
    (("Mini",), "p", (1495, 1500), (102, 136), (2014, 2027), "T", "B38", None),
    (("Mini",), "p", (1995, 2000), (178, 306), (2014, 2027), "T", "B48", None),
    # Mercedes-Benz, diesel
    (MB, "d", (2140, 2150), (109, 170), (2002, 2007), None, "OM646", None),
    (MB, "d", (2140, 2150), (109, 204), (2009, 2027), None, "OM651", None),
    (MB, "d", (1945, 1955), (150, 245), (2016, 2027), None, "OM654", None),
    (MB, "d", (2985, 2990), (190, 265), (2005, 2018), None, "OM642", None),
    (MB, "d", (2920, 2930), (286, 340), (2017, 2027), None, "OM656", None),
    (MB, "d", (3220, 3230), (197, 231), (2002, 2006), None, "OM648", None),
    # Mercedes-Benz, petrol
    (MB, "p", (1795, 1800), (143, 204), (2002, 2014), "T", "M271", None),
    (MB, "p", (1590, 1600), (122, 156), (2012, 2018), "T", "M270", r"^(A-Class|B-Class|CLA|GLA)$"),
    (MB, "p", (1990, 2000), (156, 211), (2012, 2018), "T", "M270", r"^(A-Class|B-Class|CLA|GLA)$"),
    (MB, "p", (1590, 2000), (156, 245), (2013, 2018), "T", "M274", r"^(C-Class|E-Class|GLC|SLC|SLK|CLS|GLK|V-Class|Vito)$"),
    (MB, "p", (1990, 2000), (197, 258), (2018, 2027), "T", "M264", r"^(C-Class|E-Class|GLC|CLS|SL)$"),
    (MB, "p", (1325, 1335), (109, 163), (2018, 2027), "T", "M282", r"^(A-Class|B-Class|CLA|GLA|GLB)$"),
    (MB, "p", (2495, 2500), (204, 204), (2004, 2011), "N", "M272", None),
    (MB, "p", (2995, 3000), (231, 231), (2004, 2011), "N", "M272", None),
    (MB, "p", (3495, 3500), (258, 272), (2004, 2011), "N", "M272", None),
    (MB, "p", (3495, 3500), (252, 306), (2010, 2019), "N", "M276", None),
    (MB, "p", (2995, 3000), (333, 367), (2014, 2020), "T", "M276", None),
    (MB, "p", (4660, 4665), (340, 340), (2005, 2011), "N", "M273", None),
    (MB, "p", (5460, 5465), (382, 388), (2005, 2011), "N", "M273", None),
    (MB, "p", (4660, 4665), (408, 455), (2010, 2027), "T", "M278", None),
    (MB, "p", (6200, 6210), (457, 525), (2006, 2015), None, "M156", None),
    (MB, "p", (5460, 5465), (525, 585), (2010, 2019), "T", "M157", None),
    (MB, "p", (3980, 3985), (476, 639), (2015, 2027), "T", "M177/M178", None),
    # Toyota and Lexus
    (TOY, "p", (1995, 2000), (147, 152), (2000, 2008), None, "1AZ-FE", None),
    (TOY, "p", (1985, 1990), (146, 158), (2008, 2018), None, "3ZR-FAE", None),
    (TOY, "p", (1985, 1990), (168, 174), (2018, 2027), None, "M20A-FKS", None),
    (TOY, "p", (1595, 1600), (122, 126), (2007, 2019), None, "1ZR-FE", None),
    (TOY, "p", (1595, 1600), (132, 132), (2009, 2019), None, "1ZR-FAE", None),
    (TOY, "p", (1595, 1600), (110, 110), (2001, 2007), None, "3ZZ-FE", None),
    (TOY, "p", (1790, 1800), (125, 140), (1998, 2007), None, "1ZZ-FE", None),
    (TOY, "p", (1795, 1800), (132, 140), (2007, 2027), None, "2ZR-FE", None),
    (TOY, "p", (1795, 1800), (143, 147), (2009, 2027), None, "2ZR-FAE", None),
    (TOY, "h", (1795, 1800), (98, 140), (2008, 2027), None, "2ZR-FXE", None),
    (TOY, "p", (2360, 2365), (152, 170), (2000, 2012), None, "2AZ-FE", None),
    (TOY, "p", (2490, 2495), (169, 181), (2008, 2018), None, "2AR-FE", None),
    (TOY, "p", (2485, 2490), (200, 209), (2017, 2027), None, "A25A-FKS", None),
    (TOY, "h", (2490, 2495), (150, 205), (2011, 2017), None, "2AR-FXE", None),
    (TOY, "h", (2485, 2490), (178, 309), (2018, 2027), None, "A25A-FXS", None),
    (TOY, "p", (3455, 3460), (249, 280), (2005, 2016), None, "2GR-FE", None),
    (TOY, "p", (3455, 3460), (295, 305), (2017, 2027), None, "2GR-FKS", None),
    (TOY, "p", (3955, 3960), (228, 282), (2002, 2027), None, "1GR-FE", None),
    (TOY, "p", (1495, 1500), (105, 109), (1999, 2013), None, "1NZ-FE", None),
    (TOY, "d", (1995, 2000), (116, 126), (2006, 2018), None, "1AD-FTV", None),
    (TOY, "d", (2225, 2235), (136, 177), (2005, 2018), None, "2AD-FTV/FHV", None),
    (TOY, "d", (2980, 2985), (163, 190), (2000, 2017), None, "1KD-FTV", None),
    (TOY, "d", (2750, 2760), (177, 204), (2015, 2027), None, "1GD-FTV", None),
    (TOY, "d", (4455, 4465), (220, 286), (2007, 2027), None, "1VD-FTV", None),
    # Renault and Dacia
    (REN + ("Nissan",), "d", (1460, 1465), (65, 116), (2001, 2027), None, "K9K", None),
    (REN, "p", (1595, 1600), (100, 115), (1999, 2014), "N", "K4M", "manual|auto"),
    (REN, "p", (1595, 1600), (110, 117), (2016, 2027), "N", "H4M", None),
    (REN, "p", (1595, 1600), (83, 90), (1996, 2019), "N", "K7M", None),
    (REN, "p", (1995, 2000), (135, 140), (1998, 2016), "N", "F4R", None),
    (REN, "p", (1195, 1200), (115, 130), (2012, 2019), "T", "H5Ft", None),
    (REN + NIS, "p", (1330, 1335), (115, 163), (2017, 2027), "T", "H5Ht", None),
    (REN, "p", (995, 1000), (90, 101), (2019, 2027), "T", "H4Dt", None),
    (REN, "p", (1145, 1150), (75, 75), (2000, 2016), "N", "D4F", None),
    (REN + NIS, "d", (1990, 2000), (150, 180), (2005, 2016), None, "M9R", None),
    (REN, "d", (1865, 1875), (80, 130), (1999, 2009), None, "F9Q", None),
    (REN + NIS, "d", (1595, 1600), (130, 160), (2011, 2027), None, "R9M", None),
    # Nissan
    (NIS, "p", (1595, 1600), (105, 117), (2006, 2027), "N", "HR16DE", None),
    (NIS, "p", (1995, 2000), (140, 150), (2005, 2027), "N", "MR20DE", None),
    (NIS, "p", (2485, 2490), (165, 190), (2001, 2027), "N", "QR25DE", None),
    (NIS, "p", (3495, 3500), (231, 313), (2001, 2020), "N", "VQ35DE/HR", None),
    (NIS, "p", (1195, 1200), (115, 116), (2013, 2018), "T", "HRA2DDT", None),
    # Hyundai and Kia
    (HK, "p", (1590, 1595), (120, 129), (2006, 2015), "N", "G4FC (Gamma)", None),
    (HK, "p", (1590, 1595), (123, 128), (2016, 2027), "N", "G4FG (Gamma II)", None),
    (HK, "p", (1590, 1595), (130, 140), (2010, 2020), "N", "G4FD (Gamma GDI)", None),
    (HK, "p", (1590, 1600), (175, 204), (2011, 2027), "T", "G4FJ (Gamma T-GDi)", None),
    (HK, "p", (1970, 1980), (136, 145), (2000, 2007), "N", "G4GC (Beta II)", None),
    (HK, "p", (2355, 2360), (170, 180), (2009, 2027), "N", "G4KE (Theta II)", None),
    (HK, "p", (2355, 2360), (185, 201), (2010, 2027), "N", "G4KJ (Theta II GDI)", None),
    (HK, "p", (1395, 1400), (107, 109), (2006, 2016), "N", "G4FA (Gamma)", None),
    (HK, "p", (1350, 1355), (140, 140), (2016, 2027), "T", "G4LD (Kappa T-GDi)", None),
    (HK, "p", (995, 1000), (100, 120), (2014, 2027), "T", "G3LC (Kappa T-GDi)", None),
    (HK, "d", (1580, 1585), (115, 136), (2010, 2027), None, "D4FB (U2)", None),
    (HK, "d", (1680, 1690), (115, 141), (2010, 2019), None, "D4FD (U2)", None),
    (HK, "d", (1990, 2000), (136, 185), (2009, 2027), None, "D4HA (R)", None),
    (HK, "d", (2195, 2200), (197, 202), (2009, 2027), None, "D4HB (R)", None),
    # Ford
    (FORD, "p", (1595, 1600), (100, 125), (2004, 2017), "N", "Duratec Ti-VCT (Sigma)", None),
    (FORD, "p", (1595, 1600), (150, 182), (2010, 2019), "T", "1.6 EcoBoost", None),
    (FORD, "p", (995, 1000), (100, 140), (2012, 2027), "T", "1.0 EcoBoost (Fox)", None),
    (FORD, "p", (1495, 1500), (150, 182), (2014, 2027), "T", "1.5 EcoBoost", None),
    (FORD, "p", (1995, 2000), (200, 252), (2010, 2027), "T", "2.0 EcoBoost", None),
    (FORD, "p", (2260, 2265), (270, 350), (2015, 2027), "T", "2.3 EcoBoost", None),
    (FORD, "p", (3495, 3500), (360, 450), (2010, 2027), "T", "3.5 EcoBoost", None),
    (FORD, "p", (4950, 4955), (360, 460), (2011, 2027), None, "5.0 Coyote", None),
    (FORD, "d", (1995, 2000), (115, 163), (2003, 2015), None, "2.0 TDCi (Duratorq DW10)", None),
    (FORD, "d", (1990, 2000), (120, 240), (2016, 2027), None, "2.0 EcoBlue", None),
    (FORD, "d", (1555, 1565), (90, 115), (2004, 2018), None, "1.6 TDCi (DV6)", None),
    # Peugeot, Citroen, DS (and Opel from 2019)
    (PSA, "d", (1555, 1565), (75, 120), (2004, 2027), None, "DV6 (1.6 HDi/BlueHDi)", None),
    (PSA, "d", (1995, 2000), (90, 180), (1999, 2027), None, "DW10 (2.0 HDi/BlueHDi)", None),
    (PSA, "d", (2175, 2185), (130, 204), (2000, 2018), None, "DW12 (2.2 HDi)", None),
    (PSA + ("Opel",), "d", (1495, 1500), (100, 130), (2017, 2027), None, "DV5 (1.5 BlueHDi)", None),
    (PSA, "p", (1595, 1600), (150, 272), (2006, 2027), "T", "EP6 (1.6 THP)", None),
    (PSA, "p", (1595, 1600), (115, 122), (2006, 2017), "N", "EP6 (1.6 VTi)", None),
    (PSA, "p", (1585, 1590), (106, 110), (2000, 2010), "N", "TU5JP4", None),
    (PSA, "p", (1195, 1200), (75, 155), (2012, 2027), None, "EB2 (1.2 PureTech)", None),
    (("Opel",), "p", (1195, 1200), (75, 136), (2019, 2027), None, "EB2 (1.2 PureTech)", None),
    # Opel
    (("Opel",), "p", (1595, 1600), (115, 116), (2006, 2015), "N", "A16XER/Z16XER", None),
    (("Opel",), "p", (1360, 1365), (120, 140), (2010, 2019), "T", "A14NET", None),
    (("Opel",), "p", (1395, 1400), (100, 101), (2009, 2019), "N", "A14XER", None),
    (("Opel",), "d", (1955, 1960), (130, 195), (2008, 2016), None, "A20DTH (2.0 CDTI)", None),
    # Mazda
    (("Mazda",), "p", (1995, 2000), (120, 165), (2011, 2027), "N", "PE-VPS (Skyactiv-G 2.0)", None),
    (("Mazda",), "p", (2485, 2490), (184, 194), (2012, 2027), "N", "PY-VPS (Skyactiv-G 2.5)", None),
    (("Mazda",), "d", (2185, 2195), (150, 184), (2012, 2027), None, "SH-VPTS (Skyactiv-D 2.2)", None),
    (("Mazda",), "p", (1995, 2000), (141, 150), (2002, 2012), "N", "LF (MZR 2.0)", None),
    # Honda
    (("Honda",), "p", (1495, 1500), (173, 205), (2015, 2027), "T", "L15B", None),
    (("Honda",), "p", (2350, 2360), (160, 205), (2002, 2020), "N", "K24", None),
    (("Honda",), "p", (3470, 3475), (240, 295), (1998, 2020), "N", "J35", None),
    (("Honda",), "p", (1795, 1800), (140, 142), (2005, 2015), "N", "R18", None),
    (("Honda",), "p", (1995, 2000), (306, 330), (2015, 2027), "T", "K20C1", None),
    # Subaru
    (("Subaru",), "p", (1990, 2000), (150, 156), (2011, 2027), "N", "FB20", None),
    (("Subaru",), "p", (2495, 2500), (169, 185), (2011, 2027), "N", "FB25", None),
    (("Subaru",), "p", (1990, 2000), (125, 165), (1990, 2011), "N", "EJ20", None),
    (("Subaru",), "p", (2455, 2460), (165, 175), (1996, 2012), "N", "EJ25", None),
    (("Subaru",), "p", (2455, 2460), (230, 305), (2004, 2021), "T", "EJ255/EJ257", None),
    # Volvo
    (("Volvo",), "p", (1965, 1970), (190, 320), (2013, 2027), "T", "VEP4 (Drive-E)", None),
    (("Volvo",), "d", (1965, 1970), (120, 235), (2013, 2027), None, "VED4 (Drive-E)", None),
    (("Volvo",), "d", (2395, 2405), (163, 215), (2001, 2015), None, "D5244T", None),
    # Mitsubishi
    (("Mitsubishi",), "p", (1995, 2000), (145, 150), (2007, 2027), "N", "4B11", None),
    (("Mitsubishi",), "p", (2355, 2365), (165, 170), (2007, 2027), "N", "4B12", None),
    (("Mitsubishi",), "p", (1585, 1595), (115, 117), (2010, 2027), "N", "4A92", None),
    (("Mitsubishi",), "d", (2440, 2445), (154, 181), (2015, 2027), None, "4N15", None),
    (("Mitsubishi",), "d", (2265, 2270), (148, 150), (2010, 2027), None, "4N14", None),
    # Fiat
    (("Fiat", "Alfa Romeo", "Lancia"), "d", (1905, 1915), (80, 150), (1997, 2012), None, "1.9 JTD/Multijet", None),
    (("Fiat", "Alfa Romeo", "Lancia", "Opel", "Suzuki"), "d", (1245, 1250), (69, 95), (2003, 2027), None, "1.3 Multijet", None),
    (("Fiat", "Alfa Romeo", "Lancia"), "p", (1365, 1370), (120, 150), (2007, 2027), "T", "1.4 T-Jet/MultiAir", None),
    (("Fiat", "Lancia"), "p", (1365, 1370), (75, 100), (2000, 2020), "N", "1.4 FIRE", None),
]


def turbo(row):
    if row["fuel"] != "petrol" or not row.get("torque") or not row.get("displacement"):
        return None
    return "T" if row["torque"] / (row["displacement"] / 1000) > 115 else "N"


def code_for(row):
    if not row.get("hp") or not row.get("displacement"):
        return None, 0
    fuel = {"petrol": "p", "diesel": "d", "hybrid": "h"}.get(row["fuel"])
    hits = set()
    for brands, f, cc, hp, yrs, t, code, model in R:
        if row["brand"] not in brands or f != fuel:
            continue
        if not (cc[0] <= row["displacement"] <= cc[1] and hp[0] <= row["hp"] <= hp[1] and yrs[0] <= row["year_from"] <= yrs[1]):
            continue
        if t and turbo(row) not in (t, None):
            continue
        if model in ("manual|auto",):
            if row.get("trans_type") not in ("manual", "auto"):
                continue
        elif model and not re.match(model, row["model"]):
            continue
        hits.add(code)
    return (hits.pop(), 1) if len(hits) == 1 else (None, len(hits))


def main():
    path = sys.argv[1]
    rows = json.load(open(path, encoding="utf-8"))
    stats = Counter()
    for row in rows:
        if row.get("engine_code"):
            stats["already"] += 1
            continue
        code, n = code_for(row)
        if code:
            row["engine_code"] = code
            stats["filled"] += 1
        elif n > 1:
            stats["ambiguous"] += 1
    print(dict(stats), "of", len(rows))
    if "--dry" not in sys.argv:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
