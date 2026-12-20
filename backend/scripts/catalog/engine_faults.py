"""Adds faults of the specific engine and gearbox to every catalogue entry and adjusts its reliability index.

    python3 engine_faults.py ../../app/seed/cars.json [--dry]

The generation describes the body, suspension and electrics; this script adds what depends on the powertrain:
- the known weak points of the engine family (from `engine_code`, see engine_families.py), with a reliability
  adjustment; a family with well-documented problems also lifts a «низька» confidence to «середня»;
- the known weak points of the gearbox (DQ200 dry DSG, Jatco CVT, AL4/DP0, 7G-Tronic, 09G …);
- for an engine of no known family, the typical fault of its kind (direct-injection turbo, large petrol V-engine,
  common-rail diesel, hybrid inverter, traction battery);
- for entries that had no faults at all, a baseline for the age of the car.

Verified entries are never touched. The script is idempotent: an entry that already has a fault from these tables
is skipped. The faults are reference information about the engine family, not statistics of one modification.
"""
import json
import re
import sys
from collections import Counter


def i(part, freq, cost):
    return {"part": part, "frequency": freq, "cost": cost}


Y = lambda lo=0, hi=9999: (lambda c: lo <= c["year_from"] <= hi)  # noqa: E731

# (regex on engine_code, condition or None, reliability delta, faults)
ENGINES = [
    # Volkswagen group
    (r"EA111", None, -5, [i("Розтягнення ланцюга ГРМ (EA111)", "часто", 600), i("Вейстгейт турбіни", "іноді", 450)]),
    (r"EA211 evo", None, -1, [i("Ривки на низьких обертах, ПЗ (EA211 evo)", "іноді", 200), i("Помпа і термостат (пластиковий модуль)", "іноді", 350)]),
    (r"EA211", None, 0, [i("Помпа і термостат (пластиковий модуль)", "іноді", 350)]),
    (r"EA888", Y(0, 2012), -6, [i("Витрата оливи, поршневі кільця (EA888 gen2)", "часто", 1500), i("Натягувач ланцюга ГРМ", "іноді", 700)]),
    (r"EA888", Y(2013), -2, [i("Помпа і термостат (пластиковий модуль)", "іноді", 400), i("Нагар на впускних клапанах", "рідко", 450)]),
    (r"2\.0 TFSI \(EA113\)", None, -3, [i("Кулачок і штовхач ТНВД", "іноді", 150), i("Нагар на впускних клапанах", "іноді", 450)]),
    (r"1\.8T 20V", None, -1, [i("Котушки запалювання", "іноді", 100), i("Турбіна K03", "іноді", 900)]),
    (r"2\.0 FSI", None, -2, [i("Нагар на впускних клапанах", "іноді", 400), i("Витрата оливи", "іноді", 800)]),
    (r"1\.6 8V \(EA113\)", None, 3, [i("Котушка запалювання", "рідко", 80)]),
    (r"1\.6 MPI \(EA211\)", None, 2, [i("Помпа і термостат (пластиковий модуль)", "іноді", 300)]),
    (r"2\.0 TDI PD", None, -4, [i("Насос-форсунки", "іноді", 600), i("Тріщини ГБЦ (2.0 TDI PD)", "рідко", 1500)]),
    (r"1\.9 (TDI|SDI)", None, 3, [i("Насос-форсунки або ТНВД (з віком)", "рідко", 600)]),
    (r"EA189", None, -3, [i("ТНВД CP4 і форсунки", "іноді", 1500), i("Заслінки впускного колектора", "іноді", 300)]),
    (r"EA288", None, -1, [i("Клапан і охолоджувач EGR", "іноді", 500)]),
    (r"EA896|EA897", None, -3, [i("Ланцюги ГРМ (з боку КПП)", "іноді", 2500), i("Заслінки впускного колектора", "іноді", 400)]),
    (r"EA390|VR6", None, -2, [i("Ланцюги ГРМ і натягувачі (VR6)", "іноді", 1800)]),
    (r"EA824", None, -3, [i("Ланцюги ГРМ (з боку КПП)", "іноді", 3000)]),
    (r"EA837", None, -3, [i("Витрата оливи (кільця, ранні)", "іноді", 2500), i("Помпа і термостат", "іноді", 500)]),
    (r"EA839", None, 0, [i("Помпа охолодження", "рідко", 600)]),
    (r"EA855", None, 0, [i("Котушки запалювання", "рідко", 300)]),
    # BMW and Mini
    (r"N47", None, -6, [i("Ланцюг ГРМ (з боку КПП, N47)", "часто", 2500), i("Вихрові заслінки впуску", "іноді", 400)]),
    (r"B47", None, -1, [i("Клапан EGR (відкличні кампанії)", "іноді", 600)]),
    (r"M47", None, 0, [i("Вихрові заслінки впуску", "іноді", 400)]),
    (r"M57", None, 2, [i("Вихрові заслінки впуску", "іноді", 500)]),
    (r"N57", None, 0, [i("Демпфер колінвала", "іноді", 400)]),
    (r"B57", None, 1, [i("Клапан EGR", "рідко", 600)]),
    (r"B37", None, 0, [i("Опори двигуна (3 циліндри)", "іноді", 300)]),
    (r"N52|N53", None, 0, [i("Гідрокомпенсатори і Valvetronic", "іноді", 600)]),
    (r"N54", None, -6, [i("ТНВД високого тиску (N54)", "часто", 900), i("Вейстгейти турбін", "часто", 2500)]),
    (r"N55", None, -2, [i("Помпа охолодження (електрична)", "іноді", 700), i("Прокладки кришки клапанів і фільтра оливи", "часто", 300)]),
    (r"B58", None, 2, [i("Витік охолоджувальної рідини (бачок, помпа)", "рідко", 500)]),
    (r"N46|N43", None, -2, [i("Витрата оливи, Valvetronic", "іноді", 600)]),
    (r"N20", None, -4, [i("Ланцюг ГРМ і направляючі (N20)", "іноді", 1800)]),
    (r"B48", None, 1, [i("Помпа і термостат", "рідко", 400)]),
    (r"M62|N62", None, -5, [i("Маслознімні ковпачки, витрата оливи", "часто", 1500), i("Прокладки (генератор, ГБЦ)", "іноді", 900)]),
    (r"N63", None, -8, [i("Витрата оливи, ланцюги, форсунки (N63)", "часто", 3000)]),
    (r"S63", None, -4, [i("Ланцюги ГРМ, витоки оливи (S63)", "іноді", 3000)]),
    (r"M54", None, 2, [i("Клапан вентиляції картера (CCV)", "часто", 200), i("Корпус термостата і помпа", "іноді", 300)]),
    (r"Prince", None, -6, [i("Ланцюг ГРМ і натягувач (Prince)", "часто", 900), i("Нагар на впускних клапанах", "іноді", 400)]),
    (r"Tritec", None, 0, [i("Витоки оливи", "іноді", 200)]),
    (r"B38", None, 0, [i("Опори двигуна (3 циліндри)", "іноді", 300)]),
    # Mercedes-Benz
    (r"OM646", None, -1, [i("Шайби форсунок («чорна смерть»)", "іноді", 500)]),
    (r"OM651", None, -3, [i("Форсунки Delphi (ранні)", "іноді", 1200), i("Ланцюг ГРМ", "рідко", 1500)]),
    (r"OM654", None, 1, [i("Клапан EGR", "рідко", 600)]),
    (r"OM642", None, -2, [i("Масляний теплообмінник (витік)", "часто", 900), i("Заслінки впускного колектора", "іноді", 500)]),
    (r"OM656", None, 0, [i("Клапан EGR", "рідко", 700)]),
    (r"OM648", None, 0, [i("Форсунки", "іноді", 700)]),
    (r"M271", None, -5, [i("Ланцюг ГРМ і розподільчий вал (M271)", "часто", 1500)]),
    (r"M270|M274", None, -2, [i("Регулятори фаз розподільчих валів", "іноді", 600), i("Витоки оливи", "іноді", 300)]),
    (r"M264", None, 0, [i("Помпа охолодження", "рідко", 500)]),
    (r"M282", None, 0, [i("Котушки запалювання", "рідко", 200)]),
    (r"M272", None, -6, [i("Шестерні балансирного вала (M272, до 2007)", "часто", 2500)]),
    (r"M276", None, -2, [i("Ланцюг ГРМ і натягувач (ранні)", "іноді", 1800)]),
    (r"M273", None, -3, [i("Шестерні розподільчих валів (до 2007)", "іноді", 2500)]),
    (r"M278", None, -3, [i("Ланцюги ГРМ (M278)", "іноді", 3000)]),
    (r"M156", None, -3, [i("Штовхачі розподільчих валів (M156)", "іноді", 3500)]),
    (r"M157", None, -1, [i("Ланцюги ГРМ", "рідко", 3000)]),
    (r"M177|M178", None, 0, [i("Опори двигуна, витоки оливи", "рідко", 800)]),
    # Toyota and Lexus
    (r"1AZ", None, 0, [i("Різьба болтів ГБЦ у блоці", "рідко", 1500)]),
    (r"1ZZ|3ZZ", None, -5, [i("Витрата оливи, поршневі кільця (1ZZ/3ZZ)", "часто", 1800)]),
    (r"ZR-FXE", None, 4, [i("Помпа охолодження інвертора", "рідко", 400), i("Вентилятор ВВ-батареї (чистка)", "іноді", 150)]),
    (r"[123]ZR", None, 1, [i("Помпа охолодження", "іноді", 250)]),
    (r"2AZ", None, -3, [i("Витрата оливи (кільця)", "іноді", 1500), i("Різьба болтів ГБЦ у блоці", "рідко", 1200)]),
    (r"AR-FXE|A25A-FXS", None, 4, [i("Помпа охолодження інвертора", "рідко", 400), i("Вентилятор ВВ-батареї (чистка)", "іноді", 150)]),
    (r"2AR-FE", None, 2, [i("Муфта VVT-i (стук на холодну)", "іноді", 500)]),
    (r"A25A|M20A", None, 2, [i("Помпа охолодження", "рідко", 300)]),
    (r"2GR", None, 3, [i("Помпа охолодження", "іноді", 350)]),
    (r"1GR", None, 3, [i("Прокладки ГБЦ (ранні)", "рідко", 1500)]),
    (r"1NZ-FE", None, 2, [i("Витрата оливи (з пробігом)", "іноді", 800)]),
    (r"[12]AD-F", None, -7, [i("Прокладка ГБЦ, витрата оливи (AD-FTV)", "часто", 2500)]),
    (r"1KD", None, -2, [i("Шайби і форсунки", "іноді", 900)]),
    (r"1GD", None, -1, [i("Сажовий фільтр (короткі поїздки)", "іноді", 900)]),
    (r"1VD", None, -2, [i("Витрата оливи, форсунки (1VD)", "іноді", 2500)]),
    # Renault, Dacia, Nissan
    (r"K9K", None, -4, [i("Вкладиші колінвала (провертання)", "іноді", 1500), i("Форсунки Delphi", "іноді", 800)]),
    (r"K4M", None, 2, [i("Котушки запалювання", "іноді", 120)]),
    (r"H4M|HR16", None, 2, [i("Ланцюг ГРМ", "рідко", 500)]),
    (r"K7M", None, 2, [i("Витоки оливи", "рідко", 150)]),
    (r"F4R", None, 0, [i("Фазорегулятор", "іноді", 400)]),
    (r"H5Ft", None, -6, [i("Витрата оливи, нагар (H5Ft, до 2016)", "часто", 2000)]),
    (r"H5H", None, 0, [i("Нагар на впускних клапанах", "рідко", 400)]),
    (r"H4D|H4B", None, 0, [i("Котушки запалювання", "рідко", 120)]),
    (r"D4F", None, 1, [i("Котушки запалювання, датчики", "іноді", 120)]),
    (r"M9R", None, -3, [i("Форсунки і ТНВД", "іноді", 1200), i("Турбіна", "іноді", 1000)]),
    (r"F9Q", None, -3, [i("Вкладиші колінвала, ТНВД", "іноді", 1200)]),
    (r"R9M", None, -1, [i("EGR і система AdBlue", "іноді", 700)]),
    (r"MR20", None, -2, [i("Витрата оливи (кільця)", "іноді", 1500)]),
    (r"QR25", None, -2, [i("Витрата оливи, каталізатор у колекторі", "іноді", 1500)]),
    (r"VQ35", None, 1, [i("Витрата оливи (до 2007)", "рідко", 1500)]),
    (r"HRA2", None, -3, [i("Розтягнення ланцюга ГРМ", "іноді", 800)]),
    # Hyundai and Kia
    (r"G4FC|G4FG|G4FA", None, 1, [i("Ланцюг ГРМ (шум)", "рідко", 500)]),
    (r"G4FD", None, -1, [i("Нагар на впускних клапанах", "іноді", 500)]),
    (r"G4FJ", None, -4, [i("Задири циліндрів, витрата оливи (T-GDi)", "іноді", 4000)]),
    (r"Theta II|G4K[EJ]", None, -8, [i("Задири циліндрів, вкладиші (відкликання Theta II)", "часто", 5000)]),
    (r"G4GC", None, 0, [i("Ремінь ГРМ (обрив гне клапани)", "іноді", 300)]),
    (r"G4L[CD]|G3LC", None, 0, [i("Котушки запалювання", "рідко", 150)]),
    (r"D4FB", None, -1, [i("Форсунки і ТНВД", "іноді", 800)]),
    (r"D4FD", None, -1, [i("Ланцюг ГРМ", "рідко", 900)]),
    (r"D4H[AB]", None, -1, [i("Форсунки", "іноді", 900)]),
    # Ford
    (r"Sigma", None, 2, [i("Котушки запалювання", "рідко", 120)]),
    (r"1\.6 EcoBoost", None, -6, [i("Перегрів, тріщини ГБЦ (відкликання)", "іноді", 3000)]),
    (r"1\.0 EcoBoost|M0DA|M1JE", None, -5, [i("Ремінь ГРМ в оливі, помпа, шланги охолодження", "часто", 1500)]),
    (r"1\.5 EcoBoost", None, -2, [i("Витік антифризу в циліндри (ранні)", "рідко", 3000)]),
    (r"2\.0 EcoBoost", None, -1, [i("Нагар на впускних клапанах", "іноді", 500)]),
    (r"2\.3 EcoBoost", None, -1, [i("Прокладка ГБЦ (ранні)", "рідко", 3000)]),
    (r"3\.5 EcoBoost", None, -3, [i("Розтягнення ланцюгів ГРМ", "іноді", 2500)]),
    (r"Coyote", None, 2, [i("Витрата оливи", "рідко", 1000)]),
    (r"EcoBlue|YMR6|YN2S|YLFS", None, -3, [i("Ремінь масляного насоса в оливі", "іноді", 1500)]),
    (r"DW10|UFBA", None, 2, [i("Форсунки", "іноді", 800)]),
    (r"DV6", None, -5, [i("Турбіна і сітка маслоприймача (масляне голодування)", "часто", 1500)]),
    # Peugeot, Citroen, DS, Opel
    (r"DW12", None, -1, [i("Форсунки і ТНВД", "іноді", 1000)]),
    (r"DV5", None, -1, [i("Система AdBlue", "іноді", 900)]),
    (r"THP", None, -7, [i("Ланцюг ГРМ, нагар, витрата оливи (THP)", "часто", 1500)]),
    (r"VTi", None, -3, [i("Ланцюг ГРМ і Valvetronic", "іноді", 900)]),
    (r"TU5", None, 2, [i("Котушка запалювання", "іноді", 120)]),
    (r"EB2|PureTech", Y(0, 2022), -7, [i("Ремінь ГРМ в оливі (руйнування, PureTech)", "часто", 1500)]),
    (r"EB2|PureTech", Y(2023), -2, [i("Ремінь ГРМ в оливі (контроль стану)", "іноді", 1200)]),
    (r"A16XER|Z16XER", None, -1, [i("Фазорегулятори", "іноді", 400)]),
    (r"A14NET", None, -2, [i("Турбіна, витоки оливи", "іноді", 900)]),
    (r"A14XER", None, 0, [i("Фазорегулятор", "іноді", 300)]),
    (r"A20DTH|B20DTH", None, -1, [i("EGR і впускний колектор", "іноді", 600)]),
    # Mazda, Honda, Subaru, Volvo, Mitsubishi, Fiat
    (r"PE-VPS|PY-VPS", None, 2, [i("Нагар (короткі поїздки)", "рідко", 400)]),
    (r"SH-VPTS", None, -6, [i("Пальне в оливі, ланцюг ГРМ (Skyactiv-D)", "часто", 2500)]),
    (r"MZR", None, 1, [i("Термостат", "рідко", 150)]),
    (r"L15B", None, -1, [i("Пальне в оливі (холодний клімат)", "іноді", 300)]),
    (r"K24", None, 3, [i("Привід VTC (стук на холодну)", "іноді", 400)]),
    (r"J35", None, -1, [i("Система VCM, опори двигуна", "іноді", 600)]),
    (r"R18", None, 2, [i("Регулювання клапанів", "рідко", 150)]),
    (r"K20C", None, 0, [i("Котушки запалювання", "рідко", 300)]),
    (r"FB2|FB25", None, -2, [i("Витрата оливи (ранні до 2014)", "іноді", 1500)]),
    (r"EJ25[57]", None, -5, [i("Вкладиші, кільця (перегрів турбо)", "іноді", 4000)]),
    (r"EJ2", None, -2, [i("Прокладки ГБЦ", "іноді", 1500)]),
    (r"VEP4", None, -2, [i("Витрата оливи (кільця, 2015–2017)", "іноді", 2500)]),
    (r"VED4|D4204", None, 0, [i("Форсунки і EGR", "рідко", 700)]),
    (r"D5244", None, 2, [i("Заслінки впускного колектора", "іноді", 400)]),
    (r"4B1[12]", None, 2, [i("Ланцюг ГРМ", "рідко", 500)]),
    (r"4A92", None, 0, [i("Котушки запалювання", "рідко", 100)]),
    (r"4N15", None, -1, [i("Сажовий фільтр (короткі поїздки)", "іноді", 900)]),
    (r"4N14", None, -4, [i("Ланцюг ГРМ, форсунки (4N14)", "іноді", 1500)]),
    (r"1\.9 JTD", None, 2, [i("Вихрові заслінки впуску", "іноді", 300)]),
    (r"1\.3 Multijet|A13FD", None, -1, [i("Розтягнення ланцюга ГРМ", "іноді", 700)]),
    (r"T-Jet|MultiAir", None, -2, [i("Блок MultiAir", "іноді", 1200)]),
    (r"FIRE", None, 2, [i("Котушки запалювання", "рідко", 100)]),
]


def gearbox(c, n):
    """(fault or None, delta, generic part it replaces or None)."""
    b, tt, tq, y = c["brand"], c["trans_type"], c.get("torque") or 0, c["year_from"]
    if tt == "robot" and re.search(r"DSG-7|S tronic-7", n) and tq and tq <= 250:
        return i("Мехатронік і сухе зчеплення DSG-7 (DQ200)", "часто", 1500), -3, "Мехатронік і зчеплення DSG"
    if tt == "robot" and re.search(r"DSG-6|S tronic-6", n):
        return i("Мехатронік DSG-6 (DQ250, мокре зчеплення)", "іноді", 1200), 1, "Мехатронік і зчеплення DSG"
    if tt == "robot" and b in ("Hyundai", "Kia", "Genesis") and re.search(r"DCT-7|7DCT", n):
        return i("Сухе зчеплення DCT-7", "іноді", 1300), -1, "Зчеплення роботизованої коробки"
    if tt == "robot" and re.search(r"EDC-6", n):
        return i("Сухе зчеплення й актуатори EDC-6", "іноді", 1300), -1, "Зчеплення роботизованої коробки"
    if tt == "cvt" and c["fuel"] != "hybrid" and "e-CVT" not in n:
        if b in ("Nissan", "Renault", "Dacia", "Mitsubishi", "Suzuki", "Infiniti"):
            return i("Варіатор Jatco (підшипники, ремінь)", "часто", 2000), -3, "Варіатор (ресурс, заміна рідини)"
        if b in ("Toyota", "Lexus"):
            return i("Варіатор (заміна рідини за регламентом)", "рідко", 1200), 2, "Варіатор (ресурс, заміна рідини)"
        if b == "Subaru":
            return i("Варіатор Lineartronic (ланцюг, гідроблок)", "іноді", 2000), 0, "Варіатор (ресурс, заміна рідини)"
        if b == "Honda":
            return i("Варіатор (заміна рідини, ремінь)", "іноді", 1500), 0, "Варіатор (ресурс, заміна рідини)"
    if tt == "auto" and re.search(r"АКП-4", n) and b in ("Peugeot", "Citroen", "Renault", "Dacia") and y <= 2014:
        return i("АКП-4 AL4/DP0 (гідроблок, соленоїди)", "часто", 1000), -4, None
    if tt == "auto" and re.search(r"АКП-7", n) and b == "Mercedes-Benz" and 2003 <= y <= 2014:
        return i("Плата керування 7G-Tronic", "іноді", 900), -1, None
    if tt == "auto" and re.search(r"АКП-6", n) and b in ("Volkswagen", "Skoda", "Seat", "Audi") and 2003 <= y <= 2016 \
            and (c.get("displacement") or 9999) <= 2000:
        return i("АКП-6 09G (гідроблок, фрикціони)", "іноді", 1200), -2, None
    if tt == "auto" and re.search(r"АКП-8", n) and b in ("BMW", "Audi", "Jaguar", "Land Rover", "Alfa Romeo", "Maserati", "Rolls-Royce"):
        return None, 1, None  # ZF 8HP: durable with oil changes (the oil change is already a fault entry)
    if tt == "auto" and b in ("Toyota", "Lexus") and y >= 2005:
        return None, 1, None
    return None, 0, None


def generic(c, n):
    """The typical fault of an engine of no known family."""
    fuel, d, y = c["fuel"], c.get("displacement") or 0, c["year_from"]
    turbo = fuel == "petrol" and ((c.get("torque") and d and c["torque"] / (d / 1000) > 115) or bool(re.search(
        r"\d\.\dT\b|Turbo|TSI|TFSI|T-GDi|TGDi|TCe|EcoBoost|THP|Biturbo|TBi|TFSI", n)))
    if fuel == "petrol" and turbo and y >= 2008:
        return i("Нагар на впускних клапанах (безпосереднє впорскування)", "іноді", 450)
    if fuel == "petrol" and turbo:
        return i("Турбіна і клапан перепуску", "іноді", 900)
    if fuel == "petrol" and d >= 3500:
        return i("Ланцюги ГРМ і натягувачі (V6/V8)", "рідко", 1500)
    if fuel == "petrol":
        return i("Котушки й свічки запалювання", "рідко", 150)
    if fuel == "diesel" and y >= 2003:
        return i("Форсунки Common Rail", "іноді", 900)
    if fuel == "diesel":
        return i("ТНВД і форсунки (з віком)", "іноді", 700)
    if fuel == "hybrid":
        return i("Помпа охолодження інвертора", "рідко", 400)
    if fuel == "electric":
        kwh = c.get("battery") or 60
        return i("Деградація тягової батареї (поза гарантією)", "рідко", int(round(kwh * 130, -2)))
    if fuel == "hydrogen":
        return i("Паливний елемент і баки високого тиску (сервіс)", "рідко", 5000)
    return None


def baseline(c):
    """Faults of a car whose generation was never described: by age."""
    age = 2026 - c["year_from"]
    out = [i("Підвіска (регламентний знос)", "іноді", 400)]
    if age >= 15:
        out.append(i("Електрика (проводка, датчики, вік)", "іноді", 300))
    if age >= 10:
        out.append(i("Корозія кузова (вік)", "часто" if age >= 20 else "іноді", 500))
    return out


def engine_entry(c):
    """(reliability delta, faults named with the engine family) or None."""
    code = c.get("engine_code") or ""
    for rx, cond, delta, faults in ENGINES:
        m = re.search(rx, code) if code else None
        if m and (cond is None or cond(c)):
            tag = m.group(0)
            return delta, [f if tag in f["part"] else {**f, "part": f"{f['part']} ({tag})"} for f in faults]
    return None


def apply(c):
    """Returns what was done: 'engine', 'generic' or None (already done / verified)."""
    if c["status"] == "verified":
        return None
    n = c["name"] + " " + (c.get("transmission") or "")
    issues = list(c["issues"] or [])
    eng = engine_entry(c)
    gf, gd, replaces = gearbox(c, n)
    own = eng[1] if eng else [g for g in [generic(c, n)] if g]
    have = {x["part"] for x in issues}
    if any(f["part"] in have for f in own + ([gf] if gf else [])):
        return None  # already processed
    filled_empty = not issues
    if filled_empty:
        issues = baseline(c)
    delta, kind = (eng[0], "engine") if eng else (0, "generic")
    issues += own
    if gf:
        issues = [x for x in issues if x["part"] != replaces]
        if gf["part"] not in {x["part"] for x in issues}:
            issues.append(gf)
    delta += gd
    if c.get("reliability") is not None:
        c["reliability"] = max(10, min(95, c["reliability"] + max(-10, min(8, delta))))
    if kind == "engine" and c.get("reliability_confidence") == "низька":
        c["reliability_confidence"] = "середня"  # the engine family's weak points are well documented
    c["issues"] = issues
    return kind + ("+empty" if filled_empty else "")


def main():
    path = sys.argv[1]
    rows = json.load(open(path, encoding="utf-8"))
    stats = Counter(apply(c) for c in rows)
    print(dict(stats), "of", len(rows))
    print("empty left:", sum(1 for c in rows if not c["issues"]),
          "confidence:", dict(Counter(c.get("reliability_confidence") for c in rows)))
    if "--dry" not in sys.argv:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
