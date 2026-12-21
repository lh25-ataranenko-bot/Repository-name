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
    (VAG, "p", (1795, 1800), (118, 180), (2007, 2027), "T", "1.8 TSI (EA888)", None),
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
    (BMW, "p", (2975, 3000), (300, 370), (2010, 2015), "T", "N55", None),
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
    (("Mini", "BMW"), "p", (1495, 1500), (102, 231), (2014, 2027), "T", "B38", None),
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
    (REN + ("Nissan", "Mercedes-Benz", "Lada"), "d", (1460, 1465), (65, 116), (2001, 2027), None, "K9K", None),
    (REN, "p", (1595, 1600), (100, 115), (1999, 2014), "N", "K4M", "manual|auto"),
    (REN, "p", (1595, 1600), (110, 117), (2016, 2027), "N", "H4M", None),
    (REN, "p", (1595, 1600), (83, 90), (1996, 2019), "N", "K7M", None),
    (REN, "p", (1995, 2000), (135, 140), (1998, 2016), "N", "F4R", None),
    (REN, "p", (1195, 1200), (115, 130), (2012, 2019), "T", "H5Ft", None),
    (REN + NIS, "p", (1330, 1335), (115, 163), (2017, 2027), "T", "H5Ht", None),
    (REN, "p", (995, 1000), (90, 101), (2019, 2027), "T", "H4Dt", None),
    (REN, "p", (1145, 1150), (75, 75), (2000, 2016), "N", "D4F", None),
    (REN + NIS, "d", (1990, 2000), (150, 180), (2005, 2016), None, "M9R", None),
    (REN + ("Suzuki",), "d", (1865, 1875), (80, 130), (1999, 2009), None, "F9Q", None),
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
    (FORD, "p", (1595, 1600), (100, 125), (1998, 2017), "N", "Duratec Ti-VCT (Sigma)", None),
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
    (("Opel", "Chevrolet", "Buick", "Holden"), "p", (1360, 1365), (120, 140), (2010, 2019), "T", "A14NET", None),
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
    # Mercedes-Benz, older and AMG
    (MB, "p", (1995, 2000), (129, 136), (1993, 2001), "N", "M111", None),
    (MB, "p", (1995, 2000), (163, 192), (1995, 2002), "T", "M111 Kompressor", None),
    (MB, "p", (2995, 3000), (367, 435), (2017, 2027), "T", "M256", None),
    (MB, "p", (2595, 2600), (170, 177), (1997, 2005), "N", "M112", None),
    (MB, "p", (2795, 2800), (193, 204), (1998, 2005), "N", "M112", None),
    (MB, "p", (3195, 3200), (215, 224), (1997, 2005), "N", "M112", None),
    (MB, "p", (3720, 3725), (231, 245), (1999, 2005), "N", "M112", None),
    (MB, "p", (2795, 2800), (193, 197), (1992, 1997), "N", "M104", None),
    (MB, "p", (3195, 3200), (220, 231), (1992, 1997), "N", "M104", None),
    (MB, "p", (4260, 4270), (272, 279), (1997, 2006), "N", "M113", None),
    (MB, "p", (4960, 4970), (296, 306), (1997, 2006), "N", "M113", None),
    (MB, "p", (5435, 5440), (347, 367), (1998, 2006), "N", "M113", None),
    (MB, "p", (5435, 5440), (476, 517), (2001, 2007), "T", "M113 Kompressor", None),
    (MB, "d", (2148, 2155), (102, 143), (1997, 2002), None, "OM611", None),
    # BMW, older and M
    (BMW, "p", (2975, 2985), (431, 510), (2014, 2021), "T", "S55", None),
    (BMW, "p", (2990, 3000), (480, 550), (2019, 2027), "T", "S58", None),
    (BMW, "p", (3240, 3250), (343, 360), (2000, 2006), "N", "S54", None),
    (BMW, "p", (2790, 2795), (193, 193), (1995, 2000), "N", "M52B28", None),
    (BMW, "p", (1990, 2000), (143, 143), (2001, 2003), "N", "N42", None),
    # Volkswagen group, more
    (VAG, "p", (1385, 1395), (60, 90), (1996, 2015), "N", "1.4 MPI (EA111)", None),
    (VAG, "p", (995, 1000), (60, 80), (2011, 2027), "N", "1.0 MPI (EA211)", None),
    (VAG, "p", (1595, 1600), (110, 116), (2002, 2008), "N", "1.6 FSI (EA111)", None),
    (VAG, "p", (1595, 1600), (103, 105), (2006, 2014), "N", "1.6 16V (EA111)", None),
    (VAG, "p", (1780, 1785), (120, 127), (1995, 2005), "N", "1.8 20V (EA113)", None),
    (("Audi", "Volkswagen", "Skoda"), "p", (2770, 2772), (180, 200), (1995, 2005), "N", "2.8 V6 30V", None),
    (("Audi",), "p", (2770, 2775), (190, 220), (2006, 2014), "N", "2.8 FSI V6 (EA837)", None),
    (("Audi", "Skoda", "Volkswagen"), "d", (2495, 2500), (150, 180), (1997, 2005), None, "2.5 TDI V6", r"^(A4|A6|A8|Allroad|Superb|Passat)$"),
    (("Volkswagen",), "d", (2455, 2465), (130, 174), (2003, 2010), None, "2.5 TDI R5", r"^(Touareg|Transporter|Multivan|Caravelle|California)$"),
    # Porsche
    (("Porsche",), "p", (3590, 3600), (296, 345), (1997, 2008), "N", "M96/M97", r"^(911|Boxster|Cayman)$"),
    (("Porsche",), "p", (3380, 3390), (295, 300), (1999, 2008), "N", "M96/M97", r"^(911|Boxster|Cayman)$"),
    (("Porsche",), "p", (3820, 3830), (355, 385), (2004, 2008), "N", "M97", r"^(911)$"),
    (("Porsche",), "p", (3590, 3600), (415, 530), (1998, 2010), "T", "Mezger (911 Turbo/GT2)", r"^(911)$"),
    (("Porsche",), "p", (3430, 3440), (300, 350), (2009, 2016), "N", "9A1", r"^(911|Boxster|Cayman)$"),
    (("Porsche",), "p", (3795, 3805), (385, 430), (2009, 2016), "N", "9A1", r"^(911)$"),
    (("Porsche",), "p", (2975, 2985), (370, 480), (2015, 2027), "T", "9A2", r"^(911)$"),
    (("Porsche",), "p", (3595, 3600), (290, 310), (2007, 2016), "N", "VR6 (EA390)", r"^(Cayenne|Panamera)$"),
    (("Porsche",), "p", (4800, 4810), (340, 570), (2007, 2016), None, "M48", r"^(Cayenne|Panamera)$"),
    (("Porsche",), "p", (4505, 4515), (340, 521), (2002, 2007), None, "M48", r"^(Cayenne)$"),
    (("Porsche",), "p", (1980, 1990), (237, 265), (2014, 2027), "T", "2.0 TFSI (EA888)", r"^(Macan)$"),
    (("Porsche",), "p", (2990, 3000), (340, 462), (2017, 2027), "T", "3.0 V6 (EA839)", r"^(Macan|Cayenne|Panamera)$"),
    (("Porsche",), "d", (2960, 2970), (240, 262), (2010, 2018), None, "3.0 TDI V6 (EA897)", None),
    # Lada (Largus uses Renault engines)
    (("Lada",), "p", (1590, 1600), (80, 82), (2004, 2017), "N", "ВАЗ-11183", r"^(110|2104|2105|2107|Granta|Iskra|Kalina|Priora|Samara|Samara 2|Vesta|XRAY|Niva|Niva Travel)$"),
    (("Lada",), "p", (1590, 1600), (87, 90), (2011, 2027), "N", "ВАЗ-11186", r"^(110|2104|2105|2107|Granta|Iskra|Kalina|Priora|Samara|Samara 2|Vesta|XRAY|Niva|Niva Travel)$"),
    (("Lada",), "p", (1590, 1600), (97, 98), (2007, 2018), "N", "ВАЗ-21126", r"^(110|2104|2105|2107|Granta|Iskra|Kalina|Priora|Samara|Samara 2|Vesta|XRAY|Niva|Niva Travel)$"),
    (("Lada",), "p", (1590, 1600), (106, 106), (2013, 2027), "N", "ВАЗ-21127", r"^(Granta|Kalina|Priora)$"),
    (("Lada",), "p", (1590, 1600), (106, 106), (2015, 2027), "N", "ВАЗ-21129", r"^(Vesta|XRAY)$"),
    (("Lada",), "p", (1685, 1695), (80, 83), (1994, 2027), "N", "ВАЗ-21214", r"^(Niva|Niva Travel)$"),
    (("Lada",), "p", (1595, 1600), (84, 90), (2012, 2027), "N", "K7M", r"^(Largus)$"),
    (("Lada",), "p", (1595, 1600), (102, 105), (2012, 2027), "N", "K4M", r"^(Largus)$"),
    # Opel
    (("Opel",), "p", (1595, 1600), (103, 105), (2003, 2010), "N", "Z16XEP", None),
    (("Opel",), "p", (1595, 1600), (170, 200), (2009, 2015), "T", "A16LET", None),
    (("Opel",), "p", (1595, 1600), (100, 101), (1994, 2003), "N", "X16XEL", None),
    (("Opel",), "p", (1360, 1365), (87, 90), (2004, 2010), "N", "Z14XEP", None),
    (("Opel", "Chevrolet"), "p", (1795, 1800), (140, 141), (2005, 2015), "N", "Z18XER/A18XER", None),
    (("Opel",), "p", (1795, 1800), (122, 125), (2000, 2005), "N", "Z18XE", None),
    (("Opel",), "p", (1225, 1230), (85, 86), (2009, 2019), "N", "A12XER", None),
    (("Opel",), "p", (1225, 1230), (75, 80), (2003, 2010), "N", "Z12XEP", None),
    (("Opel",), "d", (1685, 1690), (100, 130), (2003, 2015), None, "1.7 CDTI (Isuzu)", None),
    (("Opel",), "d", (1595, 1600), (110, 136), (2013, 2019), None, "B16DTH", None),
    # Ford
    (FORD, "p", (1995, 2000), (140, 145), (2000, 2015), "N", "Duratec HE 2.0", None),
    (FORD, "d", (1750, 1755), (100, 125), (2002, 2012), None, "1.8 TDCi (Lynx)", None),
    (FORD, "d", (1495, 1500), (75, 120), (2014, 2027), None, "1.5 TDCi (DV6)", None),
    (FORD + ("Volvo",), "p", (2520, 2525), (200, 230), (2004, 2012), "T", "2.5T (Volvo B5254T)", None),
    (FORD, "p", (4600, 4610), (190, 320), (1991, 2014), None, "4.6 Modular V8", None),
    (FORD, "p", (5400, 5410), (230, 310), (1997, 2014), None, "5.4 Modular V8", None),
    (FORD, "p", (2965, 2970), (200, 240), (1999, 2012), "N", "3.0 Duratec V6", None),
    (FORD, "p", (3495, 3500), (240, 290), (2006, 2020), "N", "3.5 Duratec 35 (Cyclone)", None),
    # Honda
    (("Honda",), "p", (1995, 2000), (150, 160), (2002, 2006), "N", "K20", r"^(CR-V)$"),
    (("Honda",), "p", (1995, 2000), (150, 160), (2003, 2012), "N", "K20", r"^(Accord)$"),
    (("Honda",), "p", (1995, 2000), (150, 155), (2007, 2018), "N", "R20", r"^(CR-V)$"),
    (("Honda",), "p", (1995, 2000), (200, 220), (2001, 2011), "N", "K20A (Type R)", r"^(Civic|Integra)$"),
    (("Honda",), "p", (1495, 1500), (88, 120), (2001, 2015), "N", "L15A", None),
    (("Honda",), "p", (1495, 1500), (126, 132), (2015, 2027), "N", "L15B (атмосферний)", None),
    (("Honda",), "p", (1590, 1595), (110, 125), (1990, 2005), "N", "D16", None),
    # Nissan and Infiniti
    (NIS, "p", (1995, 2000), (115, 150), (1990, 1999), "N", "SR20DE", None),
    (NIS, "p", (1995, 2000), (140, 147), (2000, 2005), "N", "QR20DE", None),
    (NIS, "p", (1595, 1600), (106, 109), (2000, 2006), "N", "QG16DE", None),
    (NIS, "p", (1595, 1600), (90, 100), (1990, 2000), "N", "GA16DE", None),
    (NIS, "p", (1615, 1620), (190, 218), (2010, 2027), "T", "MR16DDT", None),
    (NIS, "d", (2485, 2490), (133, 190), (2001, 2027), None, "YD25DDTi", None),
    (NIS, "p", (3695, 3700), (320, 355), (2007, 2027), "N", "VQ37VHR", None),
    (NIS, "p", (1195, 1200), (79, 80), (2010, 2027), "N", "HR12DE", None),
    (NIS, "p", (1195, 1200), (98, 98), (2011, 2027), None, "HR12DDR", None),
    (REN, "p", (1995, 2000), (140, 145), (2006, 2020), "N", "M4R (MR20DE)", None),
    (REN, "p", (1995, 2000), (170, 275), (2004, 2016), "T", "F4Rt", None),
    (REN, "p", (1385, 1395), (95, 98), (1999, 2015), "N", "K4J", None),
    (REN, "p", (1385, 1395), (75, 75), (1993, 2000), "N", "E7J", None),
    # Mitsubishi
    (("Mitsubishi",), "p", (1995, 2000), (240, 300), (1992, 2007), "T", "4G63T", None),
    (("Mitsubishi",), "p", (2970, 2975), (160, 222), (1990, 2006), "N", "6G72", None),
    (("Mitsubishi",), "p", (2995, 3000), (230, 240), (2007, 2027), "N", "6B31", None),
    (("Mitsubishi",), "p", (1795, 1800), (140, 143), (2007, 2027), "N", "4B10", None),
    (("Mitsubishi",), "p", (1495, 1500), (105, 109), (2004, 2027), "N", "4A91", None),
    (("Mitsubishi",), "p", (2350, 2352), (140, 160), (1990, 2012), "N", "4G64", None),
    (("Mitsubishi",), "p", (2375, 2380), (158, 165), (2003, 2012), "N", "4G69", None),
    (("Mitsubishi",), "d", (2475, 2480), (100, 178), (1990, 2015), None, "4D56", None),
    (("Mitsubishi",), "d", (3195, 3200), (160, 200), (1999, 2015), None, "4M41", None),
    # Toyota and Lexus, more
    (TOY, "p", (1295, 1300), (86, 87), (1999, 2005), "N", "2NZ-FE", None),
    (TOY, "p", (1325, 1330), (99, 101), (2008, 2027), "N", "1NR-FE", None),
    (TOY, "p", (2990, 3000), (186, 220), (1994, 2008), "N", "1MZ-FE", r"^(Camry|Avalon|RX|ES|Highlander|Sienna|Harrier|Windom|Solara)$"),
    (TOY, "p", (2995, 3000), (212, 230), (1991, 2005), "N", "2JZ-GE", r"^(Supra|IS|GS|Aristo|Crown|Mark II)$"),
    (TOY, "p", (2690, 2695), (150, 166), (2004, 2027), "N", "2TR-FE", None),
    (TOY, "p", (2670, 2675), (182, 190), (2008, 2027), "N", "1AR-FE", None),
    (TOY, "p", (1495, 1500), (103, 111), (2014, 2027), "N", "2NR-FKE", None),
    (TOY, "p", (1488, 1492), (120, 125), (2020, 2027), "N", "M15A-FKS", None),
    (TOY, "h", (1495, 1500), (70, 136), (1997, 2015), None, "1NZ-FXE", None),
    (TOY, "h", (1488, 1492), (90, 130), (2020, 2027), None, "M15A-FXE", None),
    (TOY, "p", (1760, 1765), (100, 120), (1993, 2002), "N", "7A-FE", None),
    (TOY, "p", (4660, 4670), (235, 288), (1998, 2011), "N", "2UZ-FE", None),
    (TOY, "p", (5660, 5665), (362, 383), (2007, 2027), "N", "3UR-FE", None),
    (TOY, "p", (4605, 4610), (304, 347), (2008, 2027), "N", "1UR-FE", None),
    # Suzuki
    (("Suzuki",), "p", (1585, 1590), (99, 125), (2002, 2027), "N", "M16A", None),
    (("Suzuki",), "p", (995, 1000), (65, 70), (2008, 2027), "N", "K10B", None),
    (("Suzuki",), "p", (995, 1000), (100, 112), (2016, 2027), "T", "K10C (Boosterjet)", None),
    (("Suzuki",), "p", (1240, 1245), (86, 94), (2008, 2027), "N", "K12B/K12C", None),
    (("Suzuki",), "p", (1370, 1375), (129, 140), (2015, 2027), "T", "K14C (Boosterjet)", None),
    (("Suzuki",), "p", (1370, 1375), (90, 95), (2009, 2027), "N", "K14B", None),
    (("Suzuki",), "p", (1325, 1330), (90, 94), (2000, 2010), "N", "M13A", None),
    (("Suzuki",), "p", (1488, 1492), (98, 110), (2008, 2027), "N", "M15A", None),
    (("Suzuki",), "p", (2390, 2395), (166, 169), (2008, 2027), "N", "J24B", None),
    # GM: Chevrolet, Daewoo, Cadillac, Buick, GMC, Holden
    (("Chevrolet", "Daewoo", "ZAZ"), "p", (1395, 1400), (93, 95), (2003, 2012), "N", "F14D3", None),
    (("Chevrolet", "Daewoo", "ZAZ"), "p", (1595, 1600), (105, 109), (2004, 2013), "N", "F16D3", None),
    (("Chevrolet", "Daewoo"), "p", (1795, 1800), (120, 122), (2004, 2012), "N", "F18D3", None),
    (("Chevrolet", "Daewoo"), "p", (1595, 1600), (113, 124), (2008, 2016), "N", "F16D4", None),
    (("Chevrolet", "Daewoo"), "p", (1795, 1800), (140, 141), (2008, 2016), "N", "F18D4", None),
    (("Chevrolet", "Daewoo", "Ravon"), "p", (995, 1000), (68, 68), (2010, 2027), "N", "B10D1", None),
    (("Chevrolet", "Daewoo", "Ravon"), "p", (1205, 1210), (80, 84), (2010, 2027), "N", "B12D1", None),
    (("Chevrolet", "Daewoo"), "p", (795, 800), (50, 52), (1998, 2015), "N", "F8CV", None),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (5325, 5330), (270, 320), (1999, 2013), None, "Vortec 5300", None),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (5325, 5330), (355, 360), (2014, 2027), None, "EcoTec3 5.3 (L83/L84)", None),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (6160, 6165), (403, 420), (2007, 2013), None, "Vortec 6200 (L92/L9H)", r"^(Silverado|Sierra|Tahoe|Yukon|Suburban|Escalade|Avalanche)$"),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (6160, 6165), (420, 426), (2014, 2027), None, "EcoTec3 6.2 (L86/L87)", r"^(Silverado|Sierra|Tahoe|Yukon|Suburban|Escalade)$"),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (6160, 6165), (426, 436), (2008, 2015), "N", "LS3", r"^(Corvette|Camaro)$"),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (6160, 6165), (455, 495), (2014, 2027), "N", "LT1/LT2", r"^(Corvette|Camaro)$"),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (6160, 6165), (640, 670), (2015, 2027), "T", "LT4", r"^(Corvette|Camaro|CTS|Escalade)$"),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (5660, 5670), (305, 350), (1997, 2004), "N", "LS1", r"^(Corvette|Camaro)$"),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (3560, 3570), (255, 335), (2007, 2027), "N", "3.6 HFV6 (LLT/LFX/LGX)", None),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (3560, 3570), (404, 425), (2014, 2020), "T", "3.6 Twin Turbo (LF3)", None),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (1995, 2000), (230, 275), (2012, 2027), "T", "2.0 Ecotec Turbo (LTG)", None),
    (('Chevrolet', 'Cadillac', 'Buick', 'GMC', 'Holden'), "p", (4560, 4570), (275, 320), (1993, 2011), "N", "Northstar V8", None),
    # Chrysler group
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "p", (3600, 3610), (276, 305), (2011, 2027), "N", "3.6 Pentastar", None),
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "p", (5650, 5660), (340, 400), (2003, 2027), "N", "5.7 HEMI", None),
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "p", (6410, 6420), (470, 492), (2011, 2027), "N", "6.4 HEMI (392)", None),
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "p", (6160, 6170), (700, 840), (2015, 2027), "T", "6.2 HEMI Hellcat", None),
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "p", (2355, 2365), (175, 186), (2013, 2027), "N", "2.4 Tigershark", None),
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "d", (2985, 2990), (240, 265), (2014, 2027), None, "3.0 EcoDiesel (VM A630)", None),
    (('Chrysler', 'Dodge', 'Jeep', 'Ram', 'Lancia', 'Fiat'), "p", (3700, 3705), (205, 215), (2002, 2012), "N", "3.7 PowerTech", None),
    (("Jeep", "Alfa Romeo", "Fiat"), "d", (2180, 2190), (185, 200), (2014, 2027), None, "2.2 MultiJet II", None),
    # Volvo, Saab
    (("Volvo",), "p", (2430, 2440), (140, 170), (1997, 2010), "N", "B5244S", None),
    (("Volvo",), "d", (1980, 1990), (136, 177), (2010, 2015), None, "D5204T", None),
    (("Volvo",), "d", (1995, 2000), (133, 136), (2007, 2010), None, "2.0D (PSA DW10)", None),
    (("Volvo", "Polestar", "Lynk & Co"), "h", (1965, 1970), (250, 460), (2014, 2027), None, "VEP4 (Drive-E, гібрид)", None),
    (("Saab",), "p", (1980, 1990), (150, 250), (1997, 2010), "T", "B205/B235 (Saab H)", None),
    (("Saab", "Opel"), "p", (1995, 2000), (150, 220), (2002, 2012), "T", "B207 (GM Ecotec)", None),
    # Mazda, more
    (("Mazda",), "p", (2485, 2490), (228, 256), (2016, 2027), "T", "PY-VPTS (Skyactiv-G 2.5T)", None),
    (("Mazda",), "p", (2485, 2490), (160, 172), (2007, 2013), "N", "L5-VE (MZR 2.5)", None),
    (("Mazda",), "p", (1990, 1995), (130, 140), (1997, 2002), "N", "FS", None),
    (("Mazda",), "p", (1795, 1800), (115, 122), (2002, 2013), "N", "L8 (MZR 1.8)", None),
    (("Mazda",), "p", (1495, 1500), (90, 120), (2013, 2027), "N", "P5-VPS (Skyactiv-G 1.5)", None),
    (("Mazda",), "p", (1495, 1500), (103, 111), (2003, 2012), "N", "ZY-VE", None),
    (("Mazda",), "p", (1595, 1600), (104, 109), (2003, 2013), "N", "Z6 (MZR 1.6)", None),
    # Peugeot, Citroen
    (PSA, "p", (1995, 2000), (136, 143), (1999, 2011), "N", "EW10", None),
    (PSA, "p", (1355, 1365), (73, 75), (1990, 2010), "N", "TU3", None),
    (PSA, "p", (1355, 1365), (88, 95), (2003, 2012), "N", "ET3J4", None),
    (PSA, "d", (1395, 1400), (68, 70), (2001, 2014), None, "DV4 (1.4 HDi)", None),
    (PSA, "p", (1585, 1590), (115, 116), (2011, 2027), "N", "EC5", None),
    # Fiat, Alfa Romeo
    (("Alfa Romeo",), "p", (1740, 1745), (200, 240), (2009, 2027), "T", "1750 TBi", None),
    (("Alfa Romeo", "Jeep"), "p", (1990, 1998), (200, 280), (2016, 2027), "T", "2.0 GME (MultiAir)", r"^(Giulia|Stelvio|Tonale|Wrangler|Cherokee|Compass)$"),
    (("Alfa Romeo",), "p", (1965, 1975), (150, 155), (1997, 2006), "N", "2.0 Twin Spark", None),
    (("Alfa Romeo",), "d", (2140, 2145), (136, 210), (2015, 2027), None, "2.2 JTDm (Giorgio)", None),
    (("Fiat",), "p", (1595, 1600), (110, 117), (2010, 2027), "N", "1.6 E.torQ", None),
    (("Fiat",), "p", (1580, 1582), (100, 103), (1995, 2006), "N", "1.6 16V (Torque)", None),
    (("Fiat", "Lancia"), "p", (1240, 1245), (60, 70), (1999, 2027), "N", "1.2 FIRE", None),
    # Jaguar and Land Rover
    (('Jaguar', 'Land Rover'), "d", (1995, 2000), (150, 240), (2015, 2027), None, "Ingenium 2.0D (AJ200D)", None),
    (('Jaguar', 'Land Rover'), "p", (1995, 2000), (200, 300), (2017, 2027), "T", "Ingenium 2.0P (AJ200P)", None),
    (('Jaguar', 'Land Rover'), "p", (1995, 2000), (240, 240), (2011, 2016), "T", "2.0 Si4 (Ford EcoBoost)", None),
    (('Jaguar', 'Land Rover'), "p", (2990, 3000), (340, 380), (2013, 2027), "T", "AJ126 (3.0 V6 S/C)", None),
    (('Jaguar', 'Land Rover'), "d", (2990, 2995), (211, 306), (2009, 2027), None, "3.0 TDV6/SDV6 (AJV6D)", None),
    (('Jaguar', 'Land Rover'), "d", (2718, 2722), (190, 207), (2004, 2012), None, "2.7 TDV6", None),
    (('Jaguar', 'Land Rover'), "p", (4995, 5005), (375, 600), (2009, 2027), None, "AJ133 (5.0 V8)", None),
    (('Jaguar', 'Land Rover'), "d", (2175, 2185), (150, 200), (2011, 2016), None, "2.2 TD4 (PSA DW12)", None),
    # Exotic and Chinese
    (("Aston Martin",), "p", (5930, 5940), (420, 600), (2001, 2018), "N", "5.9 V12 (AM11/AM28)", None),
    (("Bentley",), "p", (6745, 6755), (400, 537), (1990, 2020), None, "6¾ L-Series V8", None),
    (("Bentley",), "p", (5995, 6000), (552, 659), (2003, 2024), "T", "6.0 W12 (VAG)", None),
    (("Maserati",), "p", (2975, 2985), (330, 430), (2013, 2027), "T", "F160 (3.0 V6 Biturbo)", None),
    (("Chery", "Jetour", "Exeed", "Omoda", "Jaecoo"), "p", (1495, 1500), (145, 160), (2010, 2027), "T", "SQRE4T15 (ACTECO 1.5T)", None),
    (("Chery",), "p", (1495, 1500), (106, 110), (2006, 2020), "N", "SQR477F", None),
    (("Geely",), "p", (1475, 1480), (170, 180), (2018, 2027), "T", "JLH-3G15TD", None),
    (("Geely",), "p", (1965, 1970), (218, 238), (2019, 2027), "T", "JLH-4G20TD", None),
    (("Haval", "Great Wall"), "p", (1495, 1500), (143, 150), (2014, 2027), "T", "GW4G15B", None),
    (("Haval", "Great Wall", "Tank"), "p", (1965, 1970), (190, 224), (2016, 2027), "T", "GW4C20", None),
    (("BYD",), "h", (1495, 1500), (100, 700), (2021, 2027), None, "BYD472QA (Xiaoyun 1.5)", None),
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
