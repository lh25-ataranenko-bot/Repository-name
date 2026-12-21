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


GM = ("Opel", "Vauxhall", "Chevrolet", "GMC", "Cadillac", "Buick", "Holden", "Pontiac", "Saturn")
FCA = ("Fiat", "Alfa Romeo", "Lancia", "Jeep", "Dodge", "Chrysler", "Ram")
HON = ("Honda", "Acura")

# December 2026 additions: older and non-European families that cover the largest gaps.
R += [
    # Volkswagen group
    (VAG, "d", (1960, 1970), (110, 177), (2008, 2008), None, "EA189", r"^(Tiguan|Passat|Passat CC|Golf|Jetta|Touran|Octavia|Superb|Yeti|A3|A4|A5|Q5|Leon|Altea|Exeo|Sharan|Alhambra)$"),
    (VAG, "d", (1420, 1425), (68, 90), (1999, 2010), None, "1.4 TDI PD (EA188, R3)", None),
    (VAG, "d", (1890, 1900), (88, 116), (1991, 1995), None, "1.9 TDI (EA188)", None),
    (VAG, "d", (1890, 1900), (60, 70), (1989, 1994), None, "1.9 D/SD (EA827)", None),
    (VAG, "d", (2455, 2465), (112, 142), (1989, 1998), None, "2.5 TDI R5 (Audi)", None),
    (VAG, "d", (2455, 2465), (128, 175), (2003, 2010), None, "2.5 TDI R5 (BNZ/BPE)", r"^(Transporter|Multivan|Caravelle|California|Touareg)$"),
    (VAG, "d", (2490, 2500), (150, 180), (1997, 2006), None, "2.5 TDI V6 (EA330)", None),
    (VAG, "p", (1980, 1990), (100, 120), (1988, 2004), "N", "2.0 8V (EA827/EA113)", None),
    (VAG, "p", (1980, 1990), (130, 131), (2000, 2004), "N", "2.0 20V ALT (EA113)", r"^(A4|A6)$"),
    (VAG, "p", (1980, 1990), (136, 150), (1988, 1997), "N", "2.0 16V (EA827)", None),
    (VAG, "p", (1775, 1785), (73, 112), (1985, 1999), "N", "1.8 8V (EA827)", None),
    (VAG, "p", (1775, 1785), (125, 125), (1995, 2005), "N", "1.8 20V (EA113)", None),
    (VAG, "p", (1775, 1785), (129, 139), (1985, 1993), "N", "1.8 16V (EA827)", None),
    (VAG, "p", (2765, 2775), (170, 200), (1991, 2005), None, "2.8 V6 (EA835)", None),
    (VAG, "p", (2590, 2600), (145, 155), (1991, 1999), None, "2.6 V6 (EA835)", None),
    (VAG, "p", (2320, 2328), (150, 170), (1997, 2006), None, "2.3 VR5 (EA390)", None),
    (VAG, "p", (1195, 1200), (54, 70), (2001, 2014), "N", "1.2 R3 (EA111)", None),
    (VAG, "h", (1495, 1500), (200, 272), (2023, 2027), None, "1.5 TSI evo2 eHybrid (EA211)", None),
    (VAG, "h", (1495, 1500), (130, 150), (2020, 2027), None, "1.5 eTSI (EA211 evo)", None),
    (VAG, "h", (1390, 1400), (204, 245), (2014, 2023), None, "1.4 TSI eHybrid (EA211)", None),
    (VAG + ("Bentley", "Lamborghini"), "p", (3990, 3999), (420, 650), (2012, 2027), "T", "4.0 TFSI V8 (EA824/EA825)", r"^(?!911|Cayman|Boxster|718)"),
    # Porsche
    (("Porsche",), "p", (3990, 4000), (420, 650), (2016, 2027), "T", "4.0 V8 Biturbo (EA825)", r"^(Panamera|Cayenne)"),
    (("Porsche",), "p", (3995, 3999), (500, 525), (2017, 2027), "N", "4.0 MA2 (GT3)", r"^911"),
    (("Porsche",), "p", (3990, 3999), (400, 420), (2019, 2027), "N", "4.0 MA2 (GTS/GT4)", r"^(Cayman|Boxster|718)"),
    (("Porsche",), "p", (3795, 3800), (355, 355), (2004, 2008), "N", "M97 3.8", r"^911"),
    (("Porsche",), "p", (3795, 3800), (385, 408), (2008, 2012), "N", "9A1 3.8", r"^911"),
    (("Porsche",), "p", (3595, 3600), (320, 320), (2001, 2004), "N", "M96 3.6", r"^911"),
    (("Porsche",), "p", (3595, 3600), (325, 325), (2004, 2008), "N", "M97 3.6", r"^911"),
    (("Porsche",), "p", (3595, 3600), (345, 345), (2008, 2012), "N", "9A1 3.6", r"^911"),
    # Hyundai, Kia, Genesis
    (HK, "p", (1995, 2000), (150, 177), (2010, 2018), "N", "Nu 2.0 (G4NA/G4NB)", r"^(Elantra|i30|Cerato|Ceed|Forte|Soul|Veloster|Avante|ProCeed|i40)$"),
    (HK, "p", (1995, 2000), (147, 159), (2019, 2027), "N", "Smartstream G2.0 MPi (G4NH)", r"^(Elantra|Avante|Cerato|K3|Forte|Seltos|Kona)$"),
    (HK, "p", (1995, 2000), (150, 166), (2009, 2016), "N", "Theta II 2.0 (G4KD)", r"^(Sonata|ix35|Tucson|Sportage|K5|Optima|Magentis|Santa Fe|Sorento)$"),
    (HK, "p", (1995, 2000), (150, 166), (2004, 2008), "N", "Theta 2.0 (G4KA)", r"^(Sonata|K5|Optima|Magentis|Carens)$"),
    (HK, "p", (1995, 2000), (240, 275), (2010, 2027), "T", "Theta II 2.0 Turbo (G4KF/G4KH)", None),
    (HK, "p", (1970, 1980), (134, 145), (1998, 2010), "N", "Beta II 2.0 (G4GC)", r"^(Elantra|Tucson|Sportage|Cerato|Coupe|Tiburon|Soul|i30|Ceed|Matrix|Trajet|Spectra|Carens)$"),
    (HK, "p", (2495, 2500), (180, 198), (2019, 2027), "N", "Smartstream G2.5 (G4KN)", None),
    (HK, "p", (2495, 2500), (281, 304), (2020, 2027), "T", "Smartstream G2.5 T-GDi (G4KP)", None),
    (HK, "p", (3340, 3345), (360, 375), (2016, 2027), "T", "Lambda II 3.3 T-GDi (G6DP)", None),
    (HK, "p", (3340, 3345), (270, 295), (2010, 2027), "N", "Lambda II 3.3 (G6DH/G6DB)", None),
    (HK, "p", (3775, 3780), (240, 310), (2005, 2010), "N", "Lambda 3.8 (G6DA)", None),
    (HK, "p", (3775, 3780), (330, 350), (2011, 2027), "N", "Lambda II 3.8 GDi (G6DJ)", None),
    (HK, "p", (2355, 2360), (160, 179), (2004, 2008), "N", "Theta 2.4 (G4KC)", None),
    (HK, "p", (2650, 2660), (168, 200), (1998, 2012), "N", "Delta 2.7 V6 (G6BA/G6EA)", None),
    (HK, "p", (1595, 1600), (100, 112), (1999, 2011), "N", "Alpha II 1.6 (G4ED)", None),
    (HK, "p", (1490, 1500), (88, 102), (1995, 2006), "N", "Alpha 1.5 (G4EC)", None),
    (HK, "p", (1195, 1250), (75, 88), (2008, 2027), "N", "Kappa 1.2 (G4LA)", None),
    (HK, "p", (1480, 1500), (150, 170), (2020, 2027), "T", "Smartstream G1.5 T-GDi", None),
    (HK, "h", (1575, 1600), (100, 145), (2016, 2027), None, "Kappa 1.6 GDi HEV (G4LE)", r"^(Ioniq|Niro|Kona|Elantra|Avante|Ceed|XCeed|K3)$"),
    (HK, "h", (1595, 1600), (225, 270), (2020, 2027), None, "Smartstream 1.6 T-GDi HEV (G4FT)", None),
    (HK, "d", (1580, 1600), (90, 136), (2005, 2017), None, "U2 1.6 CRDi (D4FB)", None),
    (HK, "d", (1595, 1600), (115, 136), (2018, 2027), None, "Smartstream D1.6 (D4FE)", None),
    (HK, "d", (1990, 1995), (110, 151), (2001, 2010), None, "D 2.0 CRDi (D4EA)", None),
    # BMW, Mini
    (("Mini",), "d", (1990, 2000), (112, 218), (2007, 2014), None, "N47", None),
    (("Mini",), "d", (1990, 2000), (116, 231), (2015, 2027), None, "B47", None),
    (BMW, "p", (2170, 2175), (163, 170), (2000, 2006), "N", "M54B22", None),
    (BMW, "p", (2490, 2500), (170, 170), (1995, 2000), "N", "M52B25", None),
    (BMW, "p", (1990, 2000), (150, 150), (1994, 2000), "N", "M52B20", None),
    # General Motors
    (("Opel", "Vauxhall"), "p", (1995, 2000), (115, 116), (1986, 1995), "N", "C20NE (Family II)", None),
    (("Opel", "Vauxhall"), "p", (1995, 2000), (150, 150), (1986, 1995), "N", "C20XE (Family II)", None),
    (GM, "p", (2185, 2200), (136, 147), (2000, 2010), "N", "Ecotec 2.2 (Z22SE/L61)", None),
    (GM, "p", (3560, 3565), (238, 325), (2004, 2015), None, "High Feature 3.6 V6 (LY7/LLT/LFX)", None),
    (GM, "p", (3640, 3655), (305, 340), (2016, 2027), None, "3.6 V6 (LGX)", None),
    (GM, "p", (2380, 2390), (164, 185), (2005, 2017), "N", "Ecotec 2.4 (LE5/LAF/LEA)", None),
    (GM, "p", (5660, 5670), (300, 360), (1997, 2004), "N", "LS1 5.7 V8", None),
    (GM, "p", (5730, 5740), (260, 305), (1992, 1997), "N", "LT1 5.7 V8", r"^(Camaro|Firebird|Corvette|Caprice|Impala|Roadmaster)$"),
    (GM, "p", (4290, 4300), (180, 200), (1992, 2014), "N", "Vortec 4300 V6 (L35/LU3)", None),
    (GM, "p", (3785, 3795), (165, 245), (1988, 2008), None, "3800 V6 (L27/L36/L67)", None),
    (GM, "p", (5960, 5975), (295, 355), (1999, 2014), "N", "Vortec 6000 V8 (LQ4/LQ9)", None),
    (GM, "p", (3490, 3500), (195, 226), (2004, 2010), "N", "3500 V6 (LX9/LZ4)", None),
    (GM + ("Saab",), "p", (2790, 2795), (230, 330), (2005, 2017), "T", "2.8 V6 Turbo (A28NET/LP9)", None),
    (("Opel", "Vauxhall", "Holden"), "p", (1595, 1600), (106, 116), (2000, 2011), "N", "1.6 16V (Z16XE/Z16XEP)", None),
    (("Opel", "Vauxhall", "Holden"), "p", (1595, 1600), (170, 200), (2006, 2015), "T", "1.6 Turbo (Z16LET/A16LET)", None),
    (("Opel", "Vauxhall", "Holden", "Saturn", "Chevrolet"), "p", (1794, 1800), (115, 141), (1998, 2016), "N", "1.8 16V (Z18XE/Z18XER)", r"^(?!(Vibe|Prizm)$)"),
    (("Opel", "Vauxhall", "Holden", "Saab", "Cadillac", "Fiat"), "d", (1905, 1912), (100, 180), (2004, 2011), None, "1.9 CDTI / JTD (Fiat)", None),
    (("Chevrolet", "Opel", "Holden"), "d", (1990, 1992), (126, 165), (2006, 2011), None, "2.0 VCDi (Z20S)", r"^(Captiva|Antara|Cruze|Lacetti|Epica|Nubira)$"),
    (("Daewoo",), "p", (1995, 2000), (110, 140), (1997, 2012), "N", "X20SED (GM Family II 2.0)", None),
    # Ford
    (FORD + ("Mercury",), "p", (1985, 1990), (130, 136), (1993, 2004), "N", "Zetec 2.0", r"^(Mondeo|Contour|Focus|Escort|Cougar|ZX2|Tracer|Mystique)$"),
    (FORD + ("Mercury",), "p", (1795, 1800), (115, 116), (1992, 2004), "N", "Zetec 1.8", None),
    (FORD + ("Mercury", "Lincoln"), "p", (4595, 4610), (200, 330), (1991, 2014), None, "4.6 Modular V8", None),
    (FORD + ("Mercury", "Lincoln"), "p", (2950, 2970), (195, 245), (1995, 2012), "N", "3.0 Duratec V6", r"^(?!Everest)"),
    (FORD + ("Lincoln",), "p", (3720, 3735), (265, 310), (2009, 2020), "N", "3.7 Duratec 37 (Cyclone)", None),
    (FORD + ("Mercury",), "p", (2260, 2265), (150, 175), (2003, 2015), "N", "Duratec 23 (Mazda L3)", None),
    (FORD + ("Mercury",), "p", (2485, 2490), (165, 178), (2008, 2020), "N", "Duratec 25 (Mazda L5)", None),
    (FORD, "d", (2195, 2200), (100, 160), (2011, 2027), None, "2.2 TDCi (Duratorq Puma)", r"^(Ranger|Transit|Transit Custom|Tourneo Custom)$"),
    # Peugeot, Citroen
    (PSA, "p", (1995, 2000), (132, 155), (1992, 1999), "N", "XU10J4 (2.0 16V)", None),
    (PSA, "p", (1995, 2000), (121, 124), (1992, 2000), "N", "XU10J2 (2.0 8V)", None),
    (PSA, "p", (1995, 2000), (136, 143), (2000, 2015), "N", "EW10 (2.0 16V)", None),
    (PSA, "p", (1755, 1765), (88, 112), (1992, 2002), "N", "XU7 (1.8)", None),
    (PSA, "h", (1595, 1600), (180, 360), (2017, 2027), None, "1.6 PureTech Hybrid (EP6)", None),
    # Volvo
    (("Volvo",), "p", (2430, 2440), (140, 200), (1991, 1996), None, "B5254 (2.5 5-cyl)", None),
    (("Volvo",), "p", (2430, 2440), (190, 200), (1999, 2010), "T", "B5244T (2.4T)", None),
    (("Volvo",), "p", (2315, 2320), (200, 250), (1992, 2002), "T", "B5234T (2.3 T5)", None),
    (("Volvo",), "p", (1590, 1600), (100, 101), (2004, 2012), "N", "B4164S (Ford Sigma 1.6)", None),
    (("Volvo",), "p", (1595, 1600), (150, 180), (2010, 2016), "T", "B4164T (1.6 EcoBoost)", None),
    (("Volvo",), "d", (1555, 1565), (109, 115), (2005, 2016), None, "D4162T (PSA DV6)", None),
    # Mercedes-Benz
    (MB, "p", (1990, 1995), (160, 230), (2018, 2027), "T", "M260", r"^(A-Class|B-Class|CLA|GLA|GLB|CLA Shooting Brake)$"),
    (MB, "p", (1990, 2000), (190, 260), (2022, 2027), "T", "M254", r"^(C-Class|E-Class|GLC|GLC Coupe|CLE)$"),
    (MB, "h", (1990, 2000), (190, 400), (2022, 2027), None, "M254 (гібрид)", r"^(C-Class|E-Class|GLC|GLC Coupe|CLE)$"),
    (MB, "p", (1990, 1995), (300, 425), (2019, 2027), "T", "M139 (AMG 2.0)", r"^(A-Class|CLA|GLA|GLB|CLA Shooting Brake)$"),
    (MB, "p", (1990, 1995), (400, 480), (2022, 2027), "T", "M139 (AMG 2.0)", r"^(C-Class|GLC|GLC Coupe|SL|CLE)$"),
    (MB, "h", (2995, 3000), (360, 450), (2017, 2027), None, "M256 (EQ Boost)", None),
    (MB, "p", (5975, 5990), (367, 630), (1999, 2015), None, "M137/M275 V12", None),
    # Fiat group, Chrysler
    (FCA, "p", (1365, 1370), (73, 80), (2005, 2027), "N", "1.4 FIRE 8V", None),
    (FCA, "p", (1365, 1370), (90, 100), (2005, 2027), "N", "1.4 FIRE 16V", None),
    (FCA, "p", (1365, 1370), (120, 180), (2007, 2027), "T", "1.4 T-Jet/MultiAir (FIRE)", None),
    (FCA, "d", (1595, 1600), (90, 130), (2008, 2027), None, "1.6 MultiJet", None),
    (FCA, "d", (1905, 1912), (80, 150), (1997, 2011), None, "1.9 JTD/MultiJet", None),
    (FCA, "d", (1955, 1960), (135, 170), (2009, 2027), None, "2.0 MultiJet II", None),
    (FCA, "d", (2385, 2390), (130, 210), (1997, 2012), None, "2.4 JTD (5-cyl)", None),
    (("Fiat",), "p", (995, 1000), (65, 72), (2019, 2027), "N", "FireFly 1.0 (GSE)", None),
    (("Fiat", "Jeep"), "p", (995, 1000), (100, 125), (2018, 2027), "T", "FireFly 1.0 T3 (GSE)", None),
    (FCA, "p", (2425, 2432), (140, 155), (1995, 2010), "N", "2.4 DOHC (Chrysler EDZ)", None),
    (FCA, "p", (2425, 2432), (215, 235), (2003, 2010), "T", "2.4 Turbo (Chrysler EDT)", None),
    (FCA, "p", (2355, 2362), (168, 180), (2006, 2020), "N", "2.4 World Engine (GEMA)", None),
    (FCA, "p", (2355, 2362), (280, 310), (2007, 2012), "T", "2.4 Turbo (GEMA)", None),
    (FCA, "d", (2765, 2780), (150, 200), (2001, 2020), None, "2.8 CRD (VM R428)", None),
    (("Saab",), "p", (2285, 2295), (145, 260), (1990, 2010), None, "B234/B235 (2.3)", None),
    (("Saab",), "p", (1983, 1987), (129, 210), (1993, 2010), None, "B204/B205 (2.0)", None),
    # Toyota, Lexus
    (TOY, "p", (3440, 3446), (380, 440), (2017, 2027), "T", "V35A-FTS (3.4 V6 TT)", None),
    (TOY, "h", (1985, 1990), (150, 230), (2018, 2027), None, "M20A-FXS", None),
    (TOY, "p", (1995, 2000), (230, 250), (2014, 2021), "T", "8AR-FTS (2.0 Turbo)", None),
    (("Toyota", "Subaru", "Scion"), "p", (1995, 2000), (197, 210), (2012, 2021), "N", "FA20 (2.0 boxer)", r"^(86|GT86|BRZ|FR-S)$"),
    (TOY, "p", (1995, 2000), (125, 140), (1986, 2001), "N", "3S-FE", None),
    (TOY, "p", (1995, 2000), (150, 200), (1986, 2005), "N", "3S-GE", None),
    (TOY, "p", (1995, 2000), (220, 260), (1986, 1999), "T", "3S-GTE", None),
    (TOY, "p", (1985, 1990), (130, 160), (1988, 2005), "N", "1G-FE (2.0 I6)", None),
    (TOY, "p", (1330, 1335), (74, 90), (1989, 2000), "N", "4E-FE", None),
    (("Toyota", "Daihatsu"), "p", (995, 999), (65, 72), (2004, 2027), "N", "1KR-FE", None),
    (TOY, "d", (1990, 1996), (90, 116), (1999, 2009), None, "1CD-FTV (2.0 D-4D)", None),
    (TOY, "d", (1360, 1365), (68, 90), (2001, 2019), None, "1ND-TV (1.4 D-4D)", None),
    (TOY, "p", (1585, 1590), (100, 116), (1987, 2001), "N", "4A-FE", None),
    (("Toyota", "Lexus", "Pontiac"), "p", (1794, 1796), (120, 143), (1997, 2009), "N", "1ZZ-FE", r"^(?!(Solstice|G5|G6)$)"),
    (("Toyota", "Lotus"), "p", (1795, 1796), (165, 260), (1999, 2012), None, "2ZZ-GE", r"^(Celica|Corolla|Matrix|Elise|Exige|Europa|2-Eleven)"),
    (TOY, "p", (2360, 2365), (130, 151), (2000, 2013), "N", "2AZ-FE", None),
    (TOY, "p", (2996, 2998), (275, 330), (1991, 2002), "T", "2JZ-GTE", None),
    (TOY, "p", (1195, 1200), (114, 116), (2015, 2027), "T", "8NR-FTS (1.2 Turbo)", None),
    # Honda, Acura
    (HON, "p", (1995, 2000), (235, 250), (1999, 2009), "N", "F20C", r"^S2000$"),
    (HON, "p", (1335, 1345), (80, 100), (2001, 2014), "N", "L13A", None),
    (HON, "p", (2155, 2160), (130, 150), (1990, 1998), "N", "F22B", None),
    (HON, "p", (2155, 2160), (180, 220), (1991, 2001), "N", "H22A", None),
    (HON, "h", (1990, 2000), (140, 215), (2013, 2027), None, "LFA/LFB (2.0 i-MMD)", None),
    (("Acura",), "p", (3470, 3475), (240, 315), (1998, 2020), "N", "J35", None),
    (HON, "p", (3200, 3215), (220, 290), (1997, 2009), "N", "J32", None),
    # Mazda
    (("Mazda",), "p", (2255, 2262), (148, 170), (2002, 2014), "N", "L3 (MZR 2.3)", None),
    (("Mazda",), "p", (2255, 2262), (238, 265), (2005, 2013), "T", "L3-VDT (MZR 2.3 DISI Turbo)", None),
    (("Mazda",), "p", (1345, 1350), (73, 92), (2002, 2016), "N", "ZJ-VE (MZR 1.3)", None),
    (("Mazda",), "p", (1835, 1840), (110, 146), (1989, 2005), "N", "BP/FP (1.8)", None),
    (("Mazda",), "d", (2180, 2185), (110, 190), (2008, 2013), None, "R2 (MZR-CD 2.2)", None),
    # Mitsubishi, Subaru
    (("Mitsubishi",), "p", (1995, 2000), (240, 300), (2007, 2016), "T", "4B11T", None),
    (("Mitsubishi",), "p", (1830, 1836), (110, 165), (1991, 2004), None, "4G93", None),
    (("Mitsubishi",), "p", (1580, 1586), (95, 105), (2002, 2012), "N", "4G18", None),
    (("Subaru",), "p", (1990, 1995), (200, 310), (1989, 2014), "T", "EJ20 Turbo", None),
    (("Subaru",), "p", (1997, 1999), (240, 300), (2012, 2021), "T", "FA20DIT (2.0 boxer turbo)", None),
    # Nissan, Infiniti, Renault, Dacia
    (NIS, "p", (1765, 1772), (110, 128), (1999, 2008), "N", "QG18DE", None),
    (NIS, "p", (1795, 1800), (128, 132), (2012, 2027), "N", "MRA8DE", None),
    (NIS, "p", (1495, 1500), (105, 112), (2004, 2027), "N", "HR15DE", None),
    (NIS, "p", (1495, 1499), (88, 104), (1999, 2006), "N", "QG15DE", None),
    (NIS, "p", (2985, 2990), (180, 235), (1994, 2005), "N", "VQ30DE", None),
    (NIS, "p", (2995, 3000), (300, 405), (2016, 2027), "T", "VR30DDTT", None),
    (REN, "p", (995, 1000), (65, 75), (2014, 2027), "N", "H4D (SCe 1.0)", None),
    (REN, "p", (1780, 1786), (110, 122), (1995, 2003), "N", "F4P (1.8 16V)", None),
    (REN, "p", (1780, 1786), (88, 108), (1991, 2001), "N", "F3P (1.8 8V)", None),
    (REN, "p", (1995, 2000), (110, 116), (1992, 2003), "N", "F3R (2.0 8V)", None),
    # Smaller brands
    (("Daihatsu",), "p", (655, 660), (40, 68), (1990, 2005), None, "EF (0.66 kei)", None),
    (("Daihatsu",), "p", (655, 660), (40, 68), (2006, 2027), None, "KF (0.66 kei)", None),
    (("Smart",), "p", (995, 1000), (60, 102), (2007, 2014), None, "3B21 (Mitsubishi 1.0)", None),
    (("Smart",), "p", (995, 1000), (60, 75), (2014, 2020), "N", "H4D (Renault SCe 1.0)", None),
    (("Lada",), "p", (1595, 1600), (80, 82), (2004, 2020), "N", "ВАЗ-11183 (1.6 8V)", None),
    (("Lada",), "p", (1595, 1600), (87, 87), (2014, 2027), "N", "ВАЗ-11186 (1.6 8V)", None),
    (("Lada",), "p", (1595, 1600), (97, 98), (2007, 2020), "N", "ВАЗ-21126 (1.6 16V)", None),
    (("Lada",), "p", (1595, 1600), (106, 106), (2013, 2027), "N", "ВАЗ-21127 (1.6 16V)", None),
    (("Chery",), "p", (1595, 1600), (115, 130), (2006, 2020), "N", "SQR481 (ACTECO 1.6)", None),
    (("Chery",), "p", (1970, 1972), (125, 140), (2006, 2020), "N", "SQR484 (ACTECO 2.0)", None),
    (("MG",), "p", (1495, 1500), (150, 182), (2017, 2027), "T", "15S4C (SAIC 1.5T)", None),
    (("MG",), "p", (1495, 1500), (100, 120), (2012, 2027), "N", "NSE 1.5 (SAIC)", None),
    (("Geely",), "p", (1495, 1500), (90, 110), (2009, 2027), "N", "JL4G15 (1.5)", None),
    (("Changan",), "p", (1490, 1500), (150, 190), (2017, 2027), "T", "Blue Whale 1.5T (JL473ZQ)", None),
    (("SsangYong",), "d", (1995, 2000), (140, 156), (2005, 2012), None, "D20DT (2.0 Xdi)", None),
    (("SsangYong",), "d", (1995, 2000), (149, 178), (2011, 2018), None, "D20DTR (e-XDi 2.0)", None),
    (("Proton",), "p", (1595, 1600), (105, 112), (2004, 2020), "N", "CamPro S4PH (1.6)", None),
    (("Ferrari",), "p", (3850, 3905), (550, 730), (2014, 2027), "T", "F154 (3.9 V8 Twin-Turbo)", None),
    (("Lotus", "MG", "Rover"), "p", (1795, 1796), (118, 192), (1996, 2005), "N", "Rover K-Series 1.8", None),
]

CHR = ("Chrysler", "Dodge", "Plymouth", "Jeep")
R += [
    # second pass over the largest remaining gaps
    (("Opel", "Vauxhall"), "p", (1995, 2000), (130, 136), (1994, 2003), "N", "X20XEV (Ecotec 2.0 16V)", None),
    (("Opel", "Vauxhall"), "p", (1995, 2000), (190, 240), (2001, 2010), "T", "Z20LET/Z20LEH (2.0 Turbo)", None),
    (("Opel", "Vauxhall"), "p", (1995, 2000), (220, 250), (2009, 2016), "T", "A20NHT (2.0 Turbo)", None),
    (("Opel", "Vauxhall"), "p", (1995, 2000), (230, 260), (2017, 2022), "T", "2.0 Ecotec Turbo (LTG)", None),
    (GM, "p", (1995, 2000), (228, 276), (2012, 2027), "T", "2.0 Ecotec Turbo (LTG)", r"^(ATS|CTS|CT4|CT5|XT4|XT5|XT6|Malibu|Camaro|Regal|Envision|Equinox|Traverse|Blazer|Terrain|Acadia)$"),
    (("Opel", "Vauxhall"), "p", (1595, 1600), (71, 85), (1990, 2005), "N", "1.6 8V (C16NZ/X16SZR/Z16SE)", None),
    (("Opel", "Vauxhall"), "p", (1195, 1200), (65, 80), (1997, 2010), "N", "Z12XE (Ecotec 1.2)", None),
    (("Opel",), "p", (1195, 1200), (75, 136), (2017, 2018), None, "EB2 (1.2 PureTech)", r"^(Crossland|Crossland X|Grandland|Grandland X)$"),
    (("Opel", "Vauxhall"), "p", (1385, 1392), (58, 62), (1988, 2001), "N", "C14NZ/X14SZ (1.4 8V)", None),
    (("Opel", "Vauxhall"), "p", (1385, 1392), (82, 90), (1993, 2001), "N", "X14XE/C14SE (1.4)", None),
    (("Opel", "Vauxhall"), "p", (2195, 2200), (136, 147), (1995, 1999), "N", "X22XE (Ecotec 2.2)", None),
    (("Opel", "Vauxhall"), "p", (2195, 2200), (150, 155), (2003, 2010), "N", "Z22YH (2.2 Direct)", None),
    (("Opel", "Vauxhall"), "d", (1680, 1690), (57, 82), (1988, 2004), None, "1.7 D/TD (17D/Isuzu 4EE1)", None),
    (("Opel", "Vauxhall"), "d", (1955, 1960), (110, 130), (2008, 2016), None, "A20DTH (2.0 CDTI)", None),
    (("Opel", "Vauxhall"), "d", (1955, 1960), (160, 215), (2017, 2022), None, "B20DTH (2.0 CDTI)", None),
    (VAG, "d", (1960, 1970), (68, 75), (2004, 2011), None, "2.0 SDI (EA188)", None),
    (VAG, "d", (1960, 1970), (84, 180), (2009, 2015), None, "EA189", r"^(Transporter|Multivan|Caravelle|California|Amarok|Crafter)$"),
    (VAG, "d", (1960, 1970), (120, 190), (2007, 2008), None, "EA189", r"^(A4|A5|Q5|A4 Allroad|Q3)$"),
    (VAG, "d", (2960, 2970), (240, 320), (2010, 2010), None, "3.0 TDI V6 (EA897)", r"^(A7|A8)$"),
    (VAG, "p", (1980, 1990), (114, 122), (2005, 2018), "N", "2.0 8V (EA113)", None),
    (VAG, "p", (1385, 1395), (55, 64), (1990, 2005), "N", "1.4 8V (EA111)", None),
    (VAG, "p", (1385, 1395), (75, 105), (1996, 2010), "N", "1.4 16V (EA111)", None),
    (VAG, "p", (1495, 1500), (114, 176), (2017, 2027), "T", "1.5 TSI (EA211 evo)", None),
    (VAG, "p", (2220, 2230), (160, 170), (1988, 1995), "N", "2.2 5-cyl (EA828)", None),
    (VAG, "p", (2220, 2230), (200, 320), (1988, 1997), "T", "2.2 20V Turbo 5-cyl (AAN/ABY/ADU)", None),
    (VAG + ("Lamborghini",), "p", (5200, 5210), (430, 650), (2006, 2027), None, "5.2 V10 FSI", None),
    (("Porsche",), "p", (3795, 3800), (385, 430), (2008, 2019), "N", "9A1 3.8", r"^(911|Cayman|Boxster|718)"),
    (("Porsche",), "p", (3795, 3800), (500, 580), (2009, 2019), "T", "9A1 3.8 Turbo", r"^911"),
    (("McLaren",), "p", (3795, 3800), (540, 660), (2011, 2021), "T", "M838T (3.8 V8 TT)", None),
    (("McLaren",), "p", (3990, 3999), (620, 830), (2017, 2027), "T", "M840T (4.0 V8 TT)", None),
    (("Aston Martin",), "p", (5200, 5210), (600, 840), (2016, 2027), "T", "AE31 (5.2 V12 TT)", None),
    (BMW, "d", (1990, 2000), (116, 224), (2014, 2014), None, "N47", r"^(1 Series|2 Series|3 Series|4 Series|5 Series|X3|X4)$"),
    (BMW, "d", (1990, 2000), (116, 231), (2014, 2014), None, "B47", r"^(2 Series Active Tourer|2 Series Gran Tourer)$"),
    (BMW, "h", (1995, 2000), (180, 330), (2015, 2027), None, "B48 (гібрид)", None),
    (BMW, "p", (1890, 1900), (100, 120), (1991, 2001), "N", "M43B19", None),
    (BMW, "p", (1890, 1900), (138, 142), (1996, 2000), "N", "M44B19", None),
    (BMW, "p", (2490, 2500), (189, 195), (1990, 1995), "N", "M50B25", None),
    (BMW, "d", (2495, 2500), (113, 145), (1990, 2000), None, "M51 (2.5 TD/TDS)", None),
    (BMW, "p", (2975, 2985), (405, 430), (2018, 2021), "T", "S55", r"^M2"),
    (BMW, "p", (2970, 2980), (224, 235), (1997, 1999), None, "M54B30", None),
    (("Mini",), "d", (1595, 1600), (90, 122), (2007, 2010), None, "DV6 (PSA 1.6 HDi)", None),
    (("Mini",), "d", (1590, 1600), (90, 122), (2011, 2015), None, "N47D16", None),
    (("Mitsubishi",), "p", (1995, 2000), (109, 145), (1990, 2003), "N", "4G63 (2.0)", r"^(Eclipse|Galant|Space Runner|Space Wagon|Chariot|RVR|Outlander|Airtrek)$"),
    (FORD + ("Mercury",), "d", (1750, 1755), (60, 90), (1986, 1999), None, "1.8 D/TD (Endura-D)", None),
    (FORD, "d", (1750, 1755), (75, 99), (2000, 2012), None, "1.8 TDCi (Lynx)", None),
    (FORD, "d", (1995, 2000), (170, 210), (2014, 2018), None, "2.0 TDCi (Duratorq DW10)", None),
    (FORD, "p", (1995, 2000), (98, 105), (1986, 1995), "N", "2.0 OHC (Pinto)", None),
    (FORD, "p", (1995, 2000), (115, 150), (1989, 2000), "N", "2.0 DOHC (Ford I4 DOHC)", r"^(Sierra|Scorpio|Granada|Galaxy|Transit|Escort)$"),
    (FORD + ("Mazda",), "p", (1385, 1390), (75, 105), (1995, 2014), "N", "1.4 Zetec-SE/Duratec (Sigma)", r"^(?!(323|Familia|Protege|Demio)$)"),
    (FORD, "p", (995, 1000), (150, 170), (2019, 2027), "T", "1.0 EcoBoost (Fox)", None),
    (FORD + ("Lincoln", "Mercury"), "h", (2485, 2495), (170, 250), (2008, 2027), None, "2.5 Duratec Atkinson (гібрид)", None),
    (("Lincoln",), "p", (1995, 2000), (230, 255), (2013, 2027), "T", "2.0 EcoBoost", None),
    (("Lincoln",), "p", (3495, 3500), (360, 460), (2009, 2027), "T", "3.5 EcoBoost", None),
    (("Lincoln",), "p", (3495, 3500), (260, 300), (2006, 2020), "N", "3.5 Duratec 35 (Cyclone)", None),
    (("Volvo",), "p", (1995, 2000), (145, 145), (2004, 2012), "N", "B4204S3 (Ford Duratec 2.0)", None),
    (("Volvo",), "p", (1995, 2000), (203, 245), (2010, 2016), "T", "B4204T (2.0 EcoBoost)", None),
    (("Volvo",), "p", (1980, 1986), (126, 165), (1992, 2012), "N", "B5204S (2.0 5-cyl)", None),
    (("Volvo",), "p", (1980, 1986), (179, 226), (1992, 2012), "T", "B5204T (2.0T 5-cyl)", None),
    (("Volvo",), "d", (1980, 1990), (136, 181), (2006, 2009), None, "D5204T", None),
    (NIS, "p", (5550, 5555), (300, 430), (2003, 2027), "N", "VK56DE/VK56VD", None),
    (NIS, "p", (2385, 2390), (100, 160), (1988, 2004), "N", "KA24E/KA24DE", None),
    (NIS, "p", (2955, 2965), (145, 300), (1984, 1999), None, "VG30 (3.0 V6)", None),
    (NIS, "p", (995, 1000), (100, 117), (2017, 2027), "T", "HR10DDT (1.0 DIG-T)", None),
    (("Mazda",), "d", (1995, 2000), (75, 143), (1990, 2010), None, "RF (2.0 D/MZR-CD)", None),
    (("Mazda",), "p", (1595, 1600), (84, 110), (1989, 2003), "N", "B6/ZM (1.6)", None),
    (("Daihatsu",), "p", (1585, 1592), (85, 106), (1988, 2000), "N", "HD-E (1.6)", None),
    (("Daihatsu",), "p", (1295, 1300), (85, 105), (1997, 2010), "N", "K3-VE (1.3)", None),
    (("Kia",), "p", (1995, 2000), (125, 145), (1993, 2003), "N", "FE/T8D (2.0)", r"^(Clarus|Credos|Retona|Sportage|Carens|Joice|Shuma)$"),
    (REN, "d", (1865, 1875), (55, 90), (1988, 2002), None, "F8Q (1.9 D/dT)", None),
    (REN, "d", (2185, 2190), (113, 116), (1994, 2001), None, "G8T (2.2 dT)", None),
    (REN, "d", (2185, 2190), (130, 150), (2000, 2008), None, "G9T (2.2 dCi)", None),
    (REN, "p", (1990, 1998), (100, 122), (1984, 1998), "N", "J7R (2.0 8V)", None),
    (REN, "p", (1990, 1998), (136, 150), (1993, 2001), "N", "N7Q (2.0 16V)", None),
    (REN, "p", (1995, 2000), (165, 205), (1998, 2013), "N", "F4R (RS)", None),
    (REN, "p", (1995, 2000), (140, 150), (1993, 1999), "N", "F7R (2.0 16V)", None),
    (REN, "p", (1385, 1395), (55, 62), (1988, 1998), "N", "C3J/E7J (1.4 8V)", None),
    (REN, "p", (1385, 1395), (73, 76), (1999, 2012), "N", "K7J (1.4 8V)", None),
    (REN, "p", (1385, 1395), (78, 82), (1993, 2000), "N", "E7J", None),
    (("SsangYong",), "p", (1495, 1500), (135, 170), (2019, 2027), "T", "G15DF (1.5 T-GDi)", None),
    (("SsangYong",), "d", (2155, 2160), (178, 205), (2015, 2027), None, "D22DTR (e-XDi 2.2)", None),
    (("SsangYong",), "p", (2290, 2300), (140, 150), (1996, 2012), "N", "E23 (MB M161)", None),
    (("Subaru",), "p", (2455, 2460), (150, 165), (1995, 2012), "N", "EJ25", None),
    (("Subaru",), "p", (2385, 2390), (228, 280), (2018, 2027), None, "FA24 (2.4 boxer)", None),
    (("Subaru",), "d", (1995, 2000), (145, 151), (2008, 2020), None, "EE20 (2.0D boxer)", None),
    (CHR, "p", (3295, 3305), (145, 185), (1990, 2011), "N", "3.3 V6 (EGA)", None),
    (CHR, "p", (3515, 3520), (210, 260), (1993, 2010), "N", "3.5 V6 (EGJ/EGG)", None),
    (CHR, "p", (3775, 3780), (150, 220), (1990, 2011), "N", "3.8 V6 (EGH)", None),
    (CHR, "p", (1995, 1998), (130, 150), (1994, 2005), "N", "2.0 (Chrysler ECB/ECC)", None),
    (("Jeep",), "p", (2460, 2470), (100, 135), (1984, 2002), "N", "AMC 2.5 I4", None),
    (GM, "p", (3345, 3355), (160, 215), (1991, 2006), "N", "3.4 V6 (60°, LA1/L32)", None),
    (GM, "p", (6160, 6165), (400, 440), (2005, 2016), "N", "LS3 6.2 V8", None),
    (GM, "p", (6160, 6165), (450, 500), (2014, 2027), "N", "LT1 6.2 V8", None),
    (GM, "p", (6160, 6165), (556, 660), (2009, 2027), None, "LSA/LT4 6.2 V8 (компресор)", None),
    (("Cadillac",), "p", (1995, 2000), (175, 210), (2006, 2010), "T", "B207 (GM Ecotec)", r"^BLS$"),
    (MB, "p", (3495, 3500), (245, 245), (2004, 2011), "N", "M272", None),
    (MB, "p", (2290, 2300), (140, 150), (1993, 2001), "N", "M111 (2.3)", None),
    (MB, "p", (2290, 2300), (190, 200), (1996, 2002), None, "M111 Kompressor (2.3)", None),
    (MB, "d", (2495, 2500), (83, 95), (1988, 2002), None, "OM602 (2.5 D)", None),
    (MB, "d", (2495, 2500), (113, 150), (1993, 2001), None, "OM605 (2.5 TD)", None),
    (MB, "d", (1990, 1995), (160, 270), (2020, 2027), None, "OM654M", None),
    (MB, "d", (1685, 1690), (60, 95), (1997, 2005), None, "OM668 (1.7 CDI)", None),
    (MB, "p", (1990, 1995), (355, 385), (2013, 2018), "T", "M133 (AMG 2.0)", None),
    (("Alfa Romeo", "Lancia"), "p", (2955, 2962), (180, 235), (1987, 2005), None, "Busso V6 3.0", None),
    (PSA, "p", (2945, 2950), (190, 215), (1996, 2012), "N", "ES9 (3.0 V6)", None),
    (PSA, "d", (1900, 1910), (64, 92), (1986, 2003), None, "XUD9 (1.9 D/TD)", None),
    (("Fiat", "Lancia"), "p", (1745, 1750), (110, 140), (1995, 2020), "N", "1.8 16V (Fiat Torque/E.torQ)", None),
    (("Alfa Romeo",), "p", (1745, 1750), (140, 144), (1995, 2010), "N", "1.8 Twin Spark", None),
    (FCA, "p", (1330, 1335), (100, 110), (2016, 2027), "N", "FireFly 1.3 (GSE)", None),
    (FCA, "p", (1330, 1335), (145, 190), (2018, 2027), "T", "FireFly 1.3 T4 (GSE)", None),
    (FCA, "p", (870, 880), (80, 106), (2010, 2027), None, "TwinAir 0.9", None),
    (TOY, "p", (3455, 3460), (306, 320), (2005, 2021), None, "2GR-FSE", r"^(?!ES$)"),
    (TOY, "h", (3455, 3460), (229, 410), (2005, 2027), None, "2GR-FSE/FXS (гібрид)", None),
    (TOY, "p", (3455, 3460), (295, 305), (2015, 2016), None, "2GR-FKS", None),
    (TOY, "d", (2390, 2395), (145, 152), (2015, 2027), None, "2GD-FTV (2.4 D-4D)", None),
    (("Lotus",), "p", (3455, 3460), (270, 440), (2009, 2027), None, "Toyota 2GR-FE (3.5 V6)", None),
    (("Smart",), "p", (595, 700), (45, 105), (1998, 2007), None, "M160 (0.6/0.7 turbo)", None),
    (("Perodua",), "p", (995, 999), (65, 70), (2005, 2027), "N", "1KR-VE", None),
    (("Changan",), "p", (1995, 2000), (225, 240), (2017, 2027), "T", "Blue Whale 2.0T (JL486ZQ)", None),
    (("Isuzu",), "d", (2995, 3000), (130, 195), (2004, 2027), None, "4JJ1 (3.0)", None),
    (("Isuzu",), "d", (2995, 3000), (155, 165), (1998, 2003), None, "4JX1 (3.0)", None),
    (("Isuzu",), "p", (3160, 3170), (170, 220), (1990, 2004), None, "6VD1/6VE1 (3.2 V6)", None),
    (("Suzuki",), "p", (1460, 1465), (100, 106), (2014, 2027), "N", "K15B", None),
    (("Tata",), "p", (1195, 1200), (84, 90), (2014, 2027), "N", "Revotron 1.2", None),
    (("Tata",), "p", (1195, 1200), (105, 125), (2016, 2027), "T", "Revotron 1.2T", None),
    (("Tata",), "d", (2175, 2185), (138, 160), (2005, 2020), None, "2.2 VARICOR/DICOR", None),
]

GROUPS = [VAG, TOY, HK, REN, NIS, PSA, ("Opel", "Vauxhall", "Holden"), ("Ford", "Mercury", "Lincoln"), HON,
          ("BMW", "Mini"), ("Fiat", "Alfa Romeo", "Lancia"), ("Chrysler", "Dodge", "Jeep", "Ram")]


def group_of(brand):
    for g in GROUPS:
        if brand in g:
            return g[0]
    return brand


def same_engine(a, b):
    """The same engine in another entry of the group: displacement, power, torque and era all agree."""
    if a["fuel"] != b["fuel"] or abs(a["displacement"] - b["displacement"]) > 6:
        return False
    if abs(a["hp"] - b["hp"]) > max(2, 0.02 * a["hp"]) or abs(a["year_from"] - b["year_from"]) > 2:
        return False
    return not (a.get("torque") and b.get("torque") and abs(a["torque"] - b["torque"]) > 0.08 * a["torque"])


def fits_family(row, code):
    """A code from the table is only carried over within the makes and years its rules allow."""
    rules = [x for x in R if x[6] == code]
    return not rules or any(row["brand"] in x[0] and x[4][0] <= row["year_from"] <= x[4][1] for x in rules)


def from_siblings(rows):
    """Second pass: an entry gets the code that every matching entry of the same make group already carries."""
    known = {}
    for r in rows:
        if r.get("engine_code") and r.get("displacement") and r.get("hp") and r.get("year_from"):
            known.setdefault((group_of(r["brand"]), r["fuel"]), []).append(r)
    found = {}
    for i, r in enumerate(rows):
        if r.get("engine_code") or not (r.get("displacement") and r.get("hp") and r.get("year_from")) or r["fuel"] == "electric":
            continue
        codes = {k["engine_code"] for k in known.get((group_of(r["brand"]), r["fuel"]), []) if same_engine(r, k)}
        if len(codes) == 1 and fits_family(r, code := codes.pop()):
            found[i] = code
    for i, code in found.items():
        rows[i]["engine_code"] = code
    return len(found)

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
    stats["from_siblings"] = from_siblings(rows)
    print(dict(stats), "of", len(rows))
    if "--dry" not in sys.argv:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
