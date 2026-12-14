"""Faults and a reliability adjustment that come from a modification's engine and gearbox, not its generation,
and the factor from passport to real-world consumption. Shared by describe_generations.py and propagate.py."""
import re

REAL = {"petrol": 1.2, "diesel": 1.15, "hybrid": 1.2, "electric": 1.15, "hydrogen": 1.15}


def issue(part, freq, cost):
    return {"part": part, "frequency": freq, "cost": cost}


def powertrain(c):
    """(faults, reliability delta) for the engine and gearbox of modification c."""
    n, fuel, y = c["name"] + " " + (c["transmission"] or ""), c["fuel"], c["year_ref"]
    tt = {"robot": "r", "cvt": "c", "auto": "a", "manual": "m", "reducer": "e"}.get(c["trans_type"], c["trans_type"])
    out, d = [], 0
    if tt == "r":
        if re.search(r"DSG|S tronic|DQ", n):
            out.append(issue("Мехатронік і зчеплення DSG", "іноді", 1200)); d -= 4
        elif "PowerShift" in n:
            out.append(issue("Зчеплення й TCM PowerShift", "часто", 1100)); d -= 7
        elif re.search(r"DCT|EDC|PDK|SSG|ISR|F1|e-gear|Cambiocorsa|ASG|TC-SST", n):
            out.append(issue("Зчеплення роботизованої коробки", "іноді", 1500)); d -= 3
        else:
            out.append(issue("Актуатор зчеплення робота", "іноді", 450)); d -= 3
    elif tt == "c" and fuel != "hybrid" and "e-CVT" not in n:
        out.append(issue("Варіатор (ресурс, заміна рідини)", "іноді", 1600)); d -= 3
    elif tt == "a" and re.search(r"АКП-(8|9|10)", n) and fuel != "electric":
        out.append(issue("Заміна оливи АКП (регламент)", "рідко", 350))
    if fuel == "diesel":
        if y >= 2005:
            out.append(issue("Сажовий фільтр DPF і EGR", "іноді", 700)); d -= 3
        else:
            out.append(issue("Паливна апаратура (ТНВД, форсунки)", "іноді", 700)); d -= 2
        if tt == "m" and c.get("torque") and c["torque"] >= 300:
            out.append(issue("Двомасовий маховик", "іноді", 650))
    elif fuel == "petrol" and re.search(r"Turbo|TSI|TFSI|EcoBoost|T-GDi|TCe|THP|PureTech|Biturbo|Twin-Turbo|S/C|\bT\b|\dT\b|\dt\b", n):
        out.append(issue("Турбіна / нагнітач", "рідко", 1000)); d -= 2
    elif fuel == "electric":
        out.append(issue("12-В акумулятор", "іноді", 150))
        out.append(issue("Бортовий зарядний модуль", "рідко", 900))
    elif fuel == "hybrid":
        out.append(issue("12-В акумулятор", "іноді", 180))
    if y < 2000:
        out.append(issue("Корозія кузова (вік)", "часто", 500)); d -= 4
    return out, d


def real_consumption(c):
    if not c.get("cons_pass"):
        return None
    k = REAL[c["fuel"]] + (0.05 if c["fuel"] == "petrol" and (c.get("hp") or 0) > 400 else 0)
    return min(40.0 if c["fuel"] == "electric" else 25.0, round(c["cons_pass"] * k, 1))
