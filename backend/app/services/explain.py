"""Plain-language hints for people who don't know cars: what a gearbox, an engine and a body/generation code
mean and how the thing works. Each hint is {"title", "text", "facts": [...]}, or None when there is nothing
useful to say. Only well-established conventions are decoded; a code we can't read gets the general meaning.
"""

import re
from typing import Any

Hint = dict[str, Any]

# ── gearboxes ────────────────────────────────────────────────────────────────────────────────────────────

_GEARBOX: dict[str, tuple[str, str]] = {
    "manual": ("Механічна коробка (МКП)",
               "Передачі перемикає водій важелем, натискаючи педаль зчеплення. Найпростіша й найдешевша в ремонті, "
               "дає повний контроль, але в заторах втомлює. Зчеплення — витратна деталь, його міняють раз на 100–200 тис. км."),
    "auto": ("Класичний автомат (АКП)",
             "Передачі перемикаються самі. Між двигуном і коробкою стоїть гідротрансформатор — «рідинна муфта», що "
             "передає обертання через оливу, тому авто рушає й перемикається м’яко. Надійна, якщо вчасно міняти оливу "
             "(орієнтовно раз на 60 тис. км); витрата трохи вища, ніж з механікою."),
    "dct": ("Робот з двома зчепленнями (DCT)",
            "Це наче дві механічні коробки в одній: одне зчеплення відповідає за непарні передачі, друге — за парні. "
            "Наступна передача вже підготовлена, тож перемикання миттєве, а витрата низька. Ремонт мехатроніка й "
            "зчеплень дорожчий, ніж у класичного автомата; не любить довго «повзти» в заторі на півзчепленні."),
    "amt": ("Робот з одним зчепленням (AMT)",
            "Звичайна механічна коробка, у якій зчепленням і перемиканням керують електроприводи замість водія. "
            "Дешева й економна, але перемикається повільно, з помітними «кивками»; рушати краще плавно."),
    "cvt": ("Варіатор (CVT)",
            "Фіксованих передач немає: металевий ремінь або ланцюг рухається між двома шківами, що змінюють діаметр, "
            "і передаточне число змінюється плавно. Розгін без ривків, витрата низька. Не любить різких стартів, "
            "буксирування й важких причепів; олива — спеціальна, міняти її треба вчасно."),
    "ecvt": ("Гібридна коробка e-CVT",
             "Не варіатор з ременем, а планетарний механізм, що з’єднує двигун і два електромотори. Електроніка сама "
             "розподіляє, хто й скільки крутить колеса, тож змінювати передачі не потрібно. Конструкція проста й "
             "дуже надійна (Toyota, Lexus, Ford-гібриди)."),
    "dht": ("Гібридна трансмісія (DHT)",
            "Коробка, спроєктована саме для гібрида: більшість часу колеса крутить електромотор, а двигун або заряджає "
            "батарею, або підключається на швидкості через 1–3 передачі. Звичайного перемикання водій не відчуває."),
    "reducer": ("Редуктор (одна передача)",
                "Електромотор обертається від нуля до дуже високих обертів, тож коробка з передачами йому не потрібна: "
                "стоїть простий понижувальний редуктор. Розгін плавний, без пауз, а обслуговувати майже нічого."),
    "reducer2": ("Дводіапазонний редуктор",
                 "Редуктор електромобіля з двома передачами: перша дає різкий розгін зі старту, друга — економію й "
                 "вищу максимальну швидкість."),
    "mct": ("Автомат з мокрим зчепленням (MCT)",
            "Планетарний автомат, як класичний, але замість гідротрансформатора — пакет фрикційних дисків в оливі. "
            "Перемикається швидше й «пряміше», ніж звичайна АКП; ставлять на спортивні Mercedes-AMG."),
    "imt": ("Інтелектуальна механіка (iMT)",
            "Механічна коробка без педалі зчеплення: передачі перемикаєш важелем, а зчеплення вичавлює електроніка."),
}

_NAMED = [  # (pattern in the gearbox name, fact)
    (r"dq200", "DQ200 — 7-ступінчастий DSG із сухим зчепленням для моторів до ~250 Н·м. У перших роках випуску мав "
               "проблеми з мехатроніком; щільний міський рух зношує зчеплення швидше."),
    (r"dq250", "DQ250 — 6-ступінчастий DSG із мокрим зчепленням (диски в оливі): витримує більший момент, оливу міняють раз на ~60 тис. км."),
    (r"dq381", "DQ381 — 7-ступінчастий DSG із мокрим зчепленням, наступник DQ250."),
    (r"dq500", "DQ500 — посилений 7-ступінчастий DSG із мокрим зчепленням для потужних моторів."),
    (r"dl382|dl501", "S tronic для поздовжнього двигуна (Audi A4–A7, Q5) з мокрим зчепленням."),
    (r"zf 8hp|zf\)|zf 6hp|zf 9hp", "ZF — німецький виробник автоматів; 8HP вважають одним із найвдаліших класичних автоматів."),
    (r"aisin", "Aisin — японський виробник автоматів (група Toyota), відомий надійністю."),
    (r"eat8|eat6", "EAT6/EAT8 — автомати Aisin у Peugeot, Citroën, Opel, DS."),
    (r"al4", "AL4 — старий 4-ступінчастий автомат PSA/Renault; має репутацію примхливого, важливий стан оливи й клапанів."),
    (r"jatco", "Jatco — японський виробник коробок (Nissan, Renault, Mitsubishi, Suzuki)."),
    (r"lineartronic", "Lineartronic — варіатор Subaru з ланцюгом замість ременя."),
    (r"multitronic", "Multitronic — варіатор Audi старших років; дорогий у ремонті."),
    (r"x-tronic", "Xtronic — назва варіатора Nissan (виробник Jatco)."),
    (r"9g-tronic|7g-tronic", "G-Tronic — класичні автомати Mercedes-Benz (7 або 9 передач)."),
    (r"tiptronic|touchtronic|steptronic", "Tiptronic / Steptronic / Touchtronic — режим ручного перемикання в автоматі (кнопки, підрульові пелюстки або важіль)."),
    (r"сухе зчеплення", "Сухе зчеплення — диски працюють без оливи: коробка легша й економніша, але гірше переносить затори й важкі старти."),
    (r"мокре зчеплення", "Мокре зчеплення — диски в оливі: краще охолоджуються, витримують більший момент і щільний рух."),
    (r"dualogic|multimode|мультирежим|easytronic|sensodrive|2-tronic|ags|egs|asg|smt|dfn", "Це назва робота з одним зчепленням у цього виробника."),
    (r"\bf1\b|cambiocorsa|e-gear|isr|smg|r tronic", "Спортивний робот з одним зчепленням (Ferrari, Maserati, Lamborghini, BMW M, Audi): дуже швидкі, але жорсткі перемикання."),
    (r"powershift", "PowerShift — робот з двома зчепленнями у Ford; ранні версії із сухим зчепленням мали багато скарг."),
    (r"edc", "EDC — робот з двома зчепленнями у Renault і Dacia."),
    (r"pdk", "PDK — робот з двома зчепленнями у Porsche."),
    (r"s tronic", "S tronic — назва робота з двома зчепленнями в Audi."),
    (r"dsg", "DSG — назва робота з двома зчепленнями у Volkswagen, Škoda, Seat."),
    (r"ssg", "SSG / Speedshift — спортивна швидка коробка Mercedes-AMG і McLaren."),
    (r"\+ 4", "Після e-CVT стоїть ще 4-ступінчаста коробка — так у спортивних гібридах Lexus перемикання відчуваються, як в автомата."),
]


def _gearbox_kind(t: str, trans_type: str | None) -> str:
    if re.search(r"e-?cvt|voltec", t):
        return "ecvt"
    if re.search(r"\bdht\b|dht-", t):
        return "dht"
    if "2-ступ" in t:
        return "reducer2"
    if re.search(r"редуктор|reducer|kdd", t):
        return "reducer"
    if re.search(r"\bimt\b", t):
        return "imt"
    if "mct" in t:
        return "mct"
    if re.search(r"cvt|варіатор|ivt|tronic \(cvt|lineartronic|multitronic|x-tronic", t):
        return "cvt"
    if re.search(r"dsg|s tronic|pdk|dct|edc|powershift|tct|dcs|sst|ssg|lst|esg|двома", t):
        return "dct"
    if re.search(r"робот|robot|amt|амт|ркп|dualogic|multimode|мультирежим|f1|cambiocorsa|e-gear|isr|smg|r tronic|секвент", t):
        return "amt"
    if re.search(r"мкп|механ|manual", t):
        return "manual"
    if re.search(r"акп|автомат|tiptronic|touchtronic|steptronic", t):
        return "auto"
    return {"auto": "auto", "robot": "dct", "cvt": "cvt", "manual": "manual", "reducer": "reducer"}.get(trans_type or "", "")


def explain_transmission(c: dict[str, Any]) -> Hint | None:
    name = (c.get("transmission") or "").strip()
    t = name.lower()
    kind = _gearbox_kind(t, c.get("trans_type"))
    if not kind:
        return None
    if kind == "reducer" and c.get("fuel") == "hybrid":
        title, text = ("Гібрид із прямим приводом",
                       "Колеса крутить електромотор через редуктор, а двигун переважно заряджає батарею й лише на трасі "
                       "може під’єднуватися до коліс напряму. Перемикань передач немає.")
    else:
        title, text = _GEARBOX[kind]
    facts = []
    gears = re.search(r"(?:-|^)(\d{1,2})\b|(\d)\s*dct|dcs(\d)", t)
    n = next((g for g in (gears.groups() if gears else ()) if g), None)
    if n and kind not in ("reducer", "reducer2", "ecvt") and 2 < int(n) < 11:
        facts.append(f"{n} — кількість передач. Більше передач — плавніший розгін і менші оберти на трасі.")
    for pat, fact in _NAMED:
        if re.search(pat, t) and fact not in facts:
            facts.append(fact)
            if len(facts) >= 4:
                break
    return {"title": title, "text": text, "facts": facts, "label": name or None}


# ── engines ──────────────────────────────────────────────────────────────────────────────────────────────

_FUEL_TEXT = {
    "petrol": ("Бензиновий двигун",
               "Суміш повітря й бензину в циліндрах підпалюють свічки запалювання, і вибух штовхає поршні. "
               "Працює тихо й плавно, легко заводиться в мороз; витрачає більше, ніж дизель."),
    "diesel": ("Дизельний двигун",
               "Свічок запалювання немає: повітря в циліндрі так сильно стискається, що нагрівається, і впорснуте "
               "паливо спалахує саме. Великий крутний момент «знизу» й менша витрата. Дорожчий у ремонті (форсунки, "
               "сажовий фільтр DPF) і не любить лише коротких поїздок містом."),
    "electric": ("Електродвигун",
                 "Колеса крутить електромотор, що живиться від батареї. Максимальна тяга одразу зі старту, тиша й "
                 "майже нульове обслуговування (немає оливи, свічок, ременів). Запас ходу залежить від батареї й морозу."),
    "hydrogen": ("Водневий електромобіль",
                 "Колеса крутить електромотор, а струм виробляє паливна комірка з водню та кисню повітря; з вихлопу "
                 "виходить лише вода. Заправок водню в Україні практично немає."),
}
_HYBRID_TEXT = {
    "mhev": ("М’який гібрид (MHEV)",
             "Звичайний бензиновий чи дизельний двигун плюс невеликий стартер-генератор на 12–48 В. Він допомагає "
             "при розгоні й дає тихий автостарт, але сам авто не везе. Економія — до 10–15 %."),
    "series": ("Повний гібрид (послідовно-паралельний)",
               "Бензиновий двигун і електромотори з’єднані планетарним механізмом. У місті авто часто їде на самій "
               "електриці, а батарея заряджається при гальмуванні й від двигуна — від розетки заряджати не треба. "
               "Дуже економний у місті."),
    "parallel": ("Повний гібрид (паралельний)",
                 "Електромотор вбудований між двигуном і звичайною коробкою. Може недовго їхати на електриці й "
                 "допомагає двигуну при розгоні; батарея заряджається на ходу."),
    "phev": ("Плагін-гібрид (PHEV)",
             "Гібрид із великою батареєю, яку заряджають від розетки. 40–100 км можна проїхати лише на електриці, "
             "далі працює як звичайний гібрид. Вигідний, якщо є де щодня заряджатися."),
    "erev": ("Електромобіль із подовжувачем запасу ходу (EREV)",
             "Колеса завжди крутить електромотор, а невеликий бензиновий двигун лише виробляє струм, коли батарея сідає."),
}
_TURBO = re.compile(r"turbo|турбо|\btsi\b|tfsi|\btdi\b|\btce\b|ecoboost|t-?gdi|\d\.\d ?t\b|\bdci\b|\bhdi\b|crdi|tdci|\bcdi\b|\bdtec\b|i-dtec|bluehdi|\bd4d\b|"
                    r"d-4d|multijet|\bjtd|\bthp\b|t-jet|dit\b|biturbo|twin-scroll|\bvdt\b|\bvpts\b|\bdtd\b|\btd\d|\bsdv6|\btdv6")


def _turbo(c: dict[str, Any], code: str) -> bool:
    s = f"{c.get('name') or ''} {c.get('engine_code') or ''}".lower()
    if _TURBO.search(s):
        return True
    if re.match(r"^\d?[a-z]{1,2}\d{0,2}[a-z]?-f?\w*t", code.lower()) and c.get("brand") in ("Toyota", "Lexus"):
        return True  # 1GD-FTV, 8AR-FTS
    if re.match(r"^[a-z]{2}\d{2}d{1,2}tt?i?$", code.lower()):
        return True  # Nissan …DDT / …DETT
    return bool(re.search(r"\b(?:la|al)\b", s)) and c.get("brand") == "Mercedes-Benz"


def _main_code(raw: str) -> str:
    s = raw.strip()
    if s in ("", "—", "-"):
        return ""
    s = re.split(r"\s*[(/]|\s\+", s)[0].strip()
    return s.removeprefix("ВАЗ-")


def _decode_engine(brand: str, code: str, raw: str) -> list[str]:
    c, out = code.upper(), []
    if brand in ("Toyota", "Lexus") and (m := re.match(r"^(\d?)([A-Z]{1,2})(\d{2})?([A-Z])?-([A-Z]{2,4})$", c)):
        pre, fam, vol, var, suf = m.groups()
        if vol:
            out.append(f"{fam}{vol}{var or ''}: {fam} — сімейство двигунів, {vol[0]},{vol[1]} л — об’єм, {var} — версія.")
        else:
            out.append(f"{pre}{fam}: {fam} — сімейство двигунів{f', {pre} — порядковий номер у сімействі' if pre else ''}.")
        letters = {"F": "F — економічна головка з двома розподільними валами (DOHC)", "G": "G — спортивна головка DOHC",
                   "T": "T — турбіна", "X": "X — гібридна версія (цикл Аткінсона)", "S": "S — подвійне впорскування D-4S",
                   "E": "E — електронне впорскування", "V": "V — дизельна система Common Rail", "Z": "Z — механічний нагнітач",
                   "A": "A — версія для гібрида/економічна"}
        known = [letters[x] for x in suf if x in letters]
        if known:
            out.append(f"Після дефіса ({suf}): " + "; ".join(known) + ".")
    elif brand in ("Nissan", "Infiniti") and (m := re.match(r"^([A-Z]{2})(\d{2})([A-Z]+)I?$", c)):
        fam, vol, suf = m.groups()
        parts = [f"{fam} — сімейство", f"{vol[0]},{vol[1]} л — об’єм"]
        if suf.startswith("D"):
            parts.append("D — два розподільні вали (DOHC)")
        rest = suf[1:]
        if rest.startswith("D"):
            parts.append("ще одна D — безпосереднє впорскування")
        elif rest.startswith("E"):
            parts.append("E — розподілене електронне впорскування")
        if "TT" in rest:
            parts.append("TT — дві турбіни")
        elif "T" in rest:
            parts.append("T — турбіна")
        out.append(f"{c}: " + "; ".join(parts) + ".")
    elif brand in ("Honda", "Acura") and (m := re.match(r"^([A-Z]{1,2})(\d{2})([A-Z]\d?)?$", c)):
        fam, vol, var = m.groups()
        out.append(f"{c}: {fam} — сімейство, {vol[0]},{vol[1]} л — об’єм{f', {var} — версія' if var else ''}.")
    elif brand == "Subaru" and (m := re.match(r"^([A-Z]{2})(\d{2})", c)):
        fam, vol = m.groups()
        out.append(f"{fam}{vol}: {fam} — сімейство, {vol[0]},{vol[1]} л — об’єм.")
    elif brand in ("Hyundai", "Kia", "Genesis") and (m := re.search(r"\b([GDL])(\d)([A-Z]{2})\b", c)):
        f, cyl, fam = m.groups()
        fuel = {"G": "бензиновий", "D": "дизельний", "L": "на газу (LPG)"}[f]
        out.append(f"{f}{cyl}{fam}: {f} — {fuel}, {cyl} — кількість циліндрів, {fam[0]} — сімейство, {fam[1]} — версія.")
    elif brand == "Mitsubishi" and (m := re.match(r"^(\d)([A-Z])(\d{2})", c)):
        cyl, fam, var = m.groups()
        out.append(f"{cyl}{fam}{var}: {cyl} — кількість циліндрів, {fam} — сімейство, {var} — версія.")
    elif brand in ("BMW", "Mini", "Alpina") and (m := re.match(r"^([MNBS])(\d)(\d)(?:([BD])(\d{2}))?", c)):
        fam, cyl, var, f, vol = m.groups()
        fam_t = {"M": "M — двигуни старшого покоління", "N": "N — покоління 2000–2010-х",
                 "B": "B — сучасна модульна серія", "S": "S — двигуни BMW M (спортивні)"}[fam]
        cyl_t = {"3": "3 циліндри", "4": "4 циліндри", "5": "6 циліндрів", "6": "V8", "7": "V12"}.get(cyl)
        parts = [fam_t] + ([f"{cyl} — {cyl_t}"] if cyl_t else [])
        if f:
            parts += [f"{f} — {'бензин' if f == 'B' else 'дизель'}", f"{vol[0]},{vol[1]} л — об’єм"]
        out.append(f"{c}: " + "; ".join(parts) + ".")
    elif brand in ("Mercedes-Benz", "Maybach", "Smart") and (m := re.match(r"^(OM|M)\s?(\d{3})", c)):
        f, ser = m.groups()
        out.append(f"{f}{ser}: {'OM — дизельний' if f == 'OM' else 'M — бензиновий'} двигун, {ser} — номер серії.")
        if m2 := re.search(r"DE\s?(\d)(\d)", raw.upper()):
            out.append(f"DE{m2[1]}{m2[2]} — безпосереднє впорскування, {m2[1]},{m2[2]} л.")
        elif m2 := re.search(r"\bE\s?(\d)(\d)\b", raw.upper()):
            out.append(f"E{m2[1]}{m2[2]} — об’єм {m2[1]},{m2[2]} л.")
    elif brand in ("Opel", "Vauxhall") and (m := re.match(r"^([XYZAB])(\d{2})([A-Z])([A-Z]{1,3})$", c)):
        eu, vol, comp, suf = m.groups()
        euro = {"X": "Євро-2", "Y": "Євро-3", "Z": "Євро-3/4", "A": "Євро-5", "B": "Євро-6"}[eu]
        parts = [f"{eu} — екологічний клас {euro}", f"{vol[0]},{vol[1]} л — об’єм"]
        if suf.startswith("DT"):
            parts.append("DT — турбодизель")
        else:
            parts.append(f"{comp} — ступінь стиснення")
            if "T" in suf:
                parts.append("T — турбіна")
        out.append(f"{c}: " + "; ".join(parts) + ".")
    elif brand in ("Renault", "Dacia", "Nissan", "Lada", "Mercedes-Benz") and (m := re.match(r"^([A-Z])(\d)([A-Z])", c)):
        fam, d, var = m.groups()
        out.append(f"{c}: {fam} — сімейство Renault, {d} — {'дизель' if d == '9' else 'бензин'}, {var} — варіант об’єму.")
    elif brand in ("Lada", "ZAZ", "Moskvich", "GAZ", "UAZ") and re.match(r"^\d{4,5}$", c):
        out.append(f"{c} — заводський індекс: перші 3–4 цифри — модель двигуна, остання — його модифікація.")
    elif m := re.search(r"\bEA\s?(\d{3})", raw.upper()):
        out.append(f"EA{m[1]} — серія двигунів концерну Volkswagen (EA — номер розробки). Однакову серію ставлять у VW, Škoda, Audi, Seat.")
        if re.match(r"^[A-Z]{3,4}$", c):
            out.append(f"{c} — точна версія мотора (потужність, екоклас); перша літера приблизно вказує епоху: B — 2000-ні, C — 2008–2015, D — після 2015.")
    elif brand in ("Peugeot", "Citroen", "DS") and re.match(r"^(EP|EB|EC|EW|TU|XU|DV|DW)", c):
        out.append(f"{c[:2]}: {'D — дизель' if c[0] == 'D' else 'бензиновий двигун'} концерну PSA (тепер Stellantis).")
    if brand == "Subaru" or "boxer" in raw.lower():
        out.append("Опозитний двигун (boxer): циліндри лежать горизонтально один навпроти одного — низький центр ваги й менше вібрацій.")
    if re.match(r"^(13B|12A|16X|20B)", c):
        out.append("Роторний двигун Ванкеля: замість поршнів обертається трикутний ротор. Дуже компактний і крутиться до високих обертів, але п’є оливу й ресурс невеликий.")
    return out


def explain_engine(c: dict[str, Any]) -> Hint | None:
    fuel = c.get("fuel")
    raw = (c.get("engine_code") or "").strip()
    code = _main_code(raw)
    if fuel == "hybrid":
        title, text = _HYBRID_TEXT.get(c.get("hybrid_type") or "", _HYBRID_TEXT["parallel"])
    elif fuel in _FUEL_TEXT:
        title, text = _FUEL_TEXT[fuel]
    else:
        return None
    facts = []
    if fuel in ("petrol", "diesel", "hybrid") and _turbo(c, code):
        if fuel == "petrol":
            title = "Бензиновий двигун з турбіною"
        facts.append("Турбіна (турбокомпресор) використовує енергію вихлопу, щоб нагнітати в циліндри більше повітря: "
                     "малий двигун видає потужність більшого. Потребує якісної оливи й не любить різкого глушіння після навантаження.")
    if code:
        facts += _decode_engine(c.get("brand") or "", code, raw)
        facts.append("Код двигуна — заводське позначення мотора. За ним шукають запчастини, оливу й відгуки саме про цей двигун.")
    return {"title": title, "text": text, "facts": facts, "label": raw or None}


# ── body and generation code ─────────────────────────────────────────────────────────────────────────────

_BODY_TEXT = {
    "sedan": ("Седан", "Чотири двері й окремий багажник за салоном; кришка багажника відкривається без заднього скла. Тихий салон, але вантаж великого розміру не влізе."),
    "liftback": ("Ліфтбек", "Виглядає як седан, але кришка багажника відкривається разом із заднім склом — отвір великий, як у хетчбека."),
    "hatch": ("Хетчбек", "Короткий кузов із задніми дверима замість кришки багажника. Компактний для міста, а зі складеними сидіннями вміщує чимало."),
    "wagon": ("Універсал", "Подовжений дах до самого кінця кузова й великий багажник; зручно для сім’ї, дачі, собаки."),
    "crossover": ("Кросовер / позашляховик", "Високий кузов із більшим кліренсом і високою посадкою. Легше долати бордюри й ґрунтівки; повний привід є не завжди."),
    "minivan": ("Мінівен", "Високий однооб’ємний кузов, часто з 7 місцями й зсувними дверима. Максимум простору для пасажирів."),
    "van": ("Фургон / комерційний", "Кузов для вантажу або бригади: великий об’єм, проста обробка."),
    "pickup": ("Пікап", "Кабіна плюс відкрита вантажна платформа ззаду; зазвичай рамний і з повним приводом."),
    "coupe": ("Купе", "Дві двері, низький дах і спортивний силует; задні місця тісні або відсутні."),
    "cabrio": ("Кабріолет / родстер", "Дах складається (м’який або жорсткий). Родстер — двомісний варіант."),
}
_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15}
_ORD = {1: "перше", 2: "друге", 3: "третє", 4: "четверте", 5: "п’яте", 6: "шосте", 7: "сьоме", 8: "восьме", 9: "дев’яте",
        10: "десяте", 11: "одинадцяте", 12: "дванадцяте", 13: "тринадцяте", 14: "чотирнадцяте", 15: "п’ятнадцяте"}
_VAG = ("Volkswagen", "Audi", "Skoda", "Seat", "Cupra", "Porsche", "Bentley", "Lamborghini")
_MB = {"W": "седан або базовий кузов", "V": "подовжена колісна база", "S": "універсал", "C": "купе",
       "A": "кабріолет", "R": "родстер", "X": "позашляховик / кросовер", "H": "компактний кросовер"}


def _decode_gen_code(brand: str, code: str) -> list[str]:
    c = code.strip()
    if brand in ("BMW", "Mini", "Alpina") and (m := re.match(r"^([EFGUI])(\d{2})$", c)):
        era = {"E": "старіші покоління (до ~2013)", "F": "покоління 2010-х", "G": "покоління з 2015 року",
               "U": "найновіші моделі (з 2022)", "I": "електромобілі BMW i"}[m[1]]
        return [f"{c}: {m[1]} — {era}, {m[2]} — внутрішній номер проєкту. Номер не означає «новіше/старіше» — порівнюють за літерою."]
    if brand in ("Mercedes-Benz", "Maybach", "Mercedes-AMG") and (m := re.match(r"^([A-Z])(\d{3})$", c)):
        t = _MB.get(m[1])
        return [f"{c}: {m[1]} — {t}, {m[2]} — серія моделі." if t else f"{c}: {m[2]} — серія моделі."]
    if brand in ("Mercedes-Benz",) and re.match(r"^\d{3}$", c):
        return [f"{c} — серія моделі Mercedes-Benz."]
    if brand in _VAG and (m := re.match(r"^(A0|A|B|C|D)(\d{1,2})$", c)):
        cls = {"A0": "малий клас (Polo, Fabia, Ibiza)", "A": "гольф-клас (Golf, Octavia, Audi A3)",
               "B": "середній клас (Passat, Superb, Audi A4/A5)", "C": "бізнес-клас (Audi A6/A7)", "D": "представницький (Audi A8, Phaeton)"}[m[1]]
        return [f"{c}: {m[1]} — платформа «{cls}», {m[2]} — її покоління в концерні VW."]
    if brand in _VAG and re.match(r"^[0-9A-Z]{2}\d?$", c) and not re.match(r"^\d{3}$", c):
        return [f"{c} — внутрішній код моделі у Volkswagen Group. Ці два символи стоять у VIN на 7-й і 8-й позиціях, тож за VIN легко перевірити покоління."]
    if brand == "Porsche" and re.match(r"^\d{3}[A-Z]?$|^9[A-Z0-9]{2}$|^[A-Z]\d[A-Z]$", c):
        return [f"{c} — внутрішній номер проєкту Porsche (наприклад, 992 — наступник 991)."]
    if brand in ("Toyota", "Lexus") and (m := re.match(r"^([A-Z]{1,4})(\d{2,3})$", c)):
        return [f"{c}: {m[1]} — заводське позначення лінії моделі, {m[2]} — номер покоління (більше число — новіше)."]
    if brand in ("Nissan", "Infiniti", "Datsun") and (m := re.match(r"^([A-Z]{1,2})(\d{2})$", c)):
        return [f"{c}: {m[1]} — лінія моделі, {m[2]} — покоління; у Nissan число зазвичай росте на 1 з кожним новим кузовом."]
    if brand in ("Hyundai", "Kia", "Genesis") and (m := re.match(r"^([A-Z]{2,3})(\d)?$", c)):
        return [f"{c}: {m[1]} — заводський код моделі" + (f", {m[2]} — номер покоління." if m[2] else ".")]
    if brand in ("Jeep", "Chrysler", "Dodge", "Ram") and (m := re.match(r"^([A-Z]{2})(\d)?$", c)):
        return [f"{c} — заводський код кузова" + (f"; {m[2]} — друга версія кузова {m[1]}." if m[2] else ".")]
    if brand in ("Land Rover", "Jaguar") and re.match(r"^[LXP]\d{3}A?$", c):
        return [f"{c} — внутрішній номер проєкту {brand} (L — Land Rover, X — Jaguar)."]
    if brand in ("Lada", "ZAZ", "GAZ", "Moskvich", "UAZ", "IZh", "VAZ") and re.match(r"^\d{4,5}$", c):
        cls = {"1": "особливо малий клас", "2": "малий клас", "3": "середній клас"}.get(c[0], "клас")
        return [f"{c} — заводський індекс радянського зразка: {c[0]} — {cls} за об’ємом двигуна, {c[1]} — легковий автомобіль, "
                f"{c[2:4]} — номер моделі" + (f", {c[4]} — модифікація." if len(c) == 5 else ".")]
    if brand in ("Chevrolet", "Daewoo", "Ravon") and (m := re.match(r"^([A-Z])(\d{3})$", c)):
        return [f"{c} — код платформи GM Korea (Daewoo): {m[1]} — лінія моделі, {m[2]} — покоління/версія."]
    if brand in ("Opel", "Vauxhall") and re.match(r"^[A-M]$", c):
        return [f"{c} — Opel позначає покоління літерами за алфавітом: пізніша літера — новіше покоління."]
    if brand == "Ford" and re.match(r"^[A-Z]\d{3}$", c):
        return [f"{c} — внутрішній номер проєкту Ford."]
    if re.match(r"^[A-Z]{1,3}\d{0,3}[A-Z]?$", c) and len(c) >= 2:
        return [f"{c} — заводський код кузова. Він є в документах (а часто й у VIN); за ним шукають запчастини й відгуки саме про це покоління."]
    return []


def explain_generation(c: dict[str, Any]) -> Hint | None:
    g = (c.get("generation") or "").strip()
    if not g:
        return None
    brand = c.get("brand") or ""
    facts: list[str] = []
    m = re.match(r"^(X{0,1}(?:IX|IV|V?I{0,3}|X{1,2}I{0,3}|XI{0,3}V?))\b\s*(?:\((.*)\))?", g)
    rom, inner = (m.group(1), m.group(2)) if m and m.group(1) in _ROMAN else (None, None)
    code = g
    if rom:
        facts.append(f"{rom} — {_ORD[_ROMAN[rom]]} покоління моделі (римська цифра).")
        code = inner or ""
    elif mk := re.match(r"^Mk\s?(\d{1,2})", g):
        facts.append(f"Mk{mk[1]} — Mark {mk[1]}, тобто {_ORD.get(int(mk[1]), mk[1] + '-те')} покоління моделі.")
        code = ""
    elif re.match(r"^\d{4}[–-](\d{4})?$", g):
        facts.append("Окремого коду в цього покоління немає — його позначають роками випуску.")
        code = ""
    elif mm := re.match(r"^([^()]+?)\s*\((.*)\)$", g):
        code, inner = mm.group(1), mm.group(2)
    notes = inner or (g if not rom else "")
    if re.search(r"рестайлінг|facelift|\bfl\b|\blci\b", g.lower()):
        facts.append("Рестайлінг — оновлена версія того ж покоління: інші фари, бампери, салон, часом двигуни й електроніка.")
    if re.search(r"\(US\)|\bUS\b", g):
        facts.append("US — версія для ринку США; може відрізнятися розмірами, двигунами й обладнанням від європейської.")
    for part in [p.strip() for p in re.split(r"[,/]", code or "") if p.strip()]:
        if re.search(r"рестайлінг|\bUS\b|седан|tourer", part, re.I):
            continue
        facts += _decode_gen_code(brand, part)
    if inner and not rom:
        for part in [p.strip() for p in re.split(r"[,/]", inner) if p.strip()]:
            if not re.search(r"рестайлінг|\bUS\b", part):
                facts += _decode_gen_code(brand, part)
    del notes
    title = f"Покоління {g}"
    text = ("Покоління — версія моделі, що випускається кілька років без докорінних змін; наступне покоління "
            "отримує новий кузов і техніку.")
    return {"title": title, "text": text, "facts": list(dict.fromkeys(facts)), "label": g}


def explain_body(c: dict[str, Any]) -> Hint | None:
    b = _BODY_TEXT.get(c.get("body") or "")
    if not b:
        return None
    return {"title": b[0], "text": b[1], "facts": [], "label": b[0]}


# ── drive and driver assists ─────────────────────────────────────────────────────────────────────────────

_DRIVE_TEXT = {
    "FWD": ("Передній привід",
            "Двигун крутить передні колеса — вони й тягнуть, і керують. Найпоширеніший варіант: легший, дешевший, "
            "економніший і дає більше місця в салоні. На слизькому поводиться передбачувано, але при різкому старті "
            "чи в гору на льоду передні колеса можуть буксувати."),
    "RWD": ("Задній привід",
            "Тягнуть задні колеса, а передні лише керують. Краща розвісовка й керованість, тому його люблять спортивні "
            "та преміальні авто. На снігу й льоду потребує обережності: задню вісь може занести (допомагає система стабілізації)."),
    "AWD": ("Повний привід",
            "Тягнуть усі чотири колеса, тож авто впевненіше рушає й розганяється на снігу, ґрунті й мокрій дорозі. "
            "Важчий і трохи ненажерливіший. Важливо: гальмує повнопривідне авто так само, як інше, — на льоду швидкість усе одно треба знижувати."),
}
_AWD_NAMES = [(r"quattro", "quattro — так Audi називає свій повний привід."), (r"xdrive", "xDrive — повний привід BMW."),
              (r"4matic", "4MATIC — повний привід Mercedes-Benz."), (r"4motion", "4MOTION — повний привід Volkswagen."),
              (r"all4", "ALL4 — повний привід MINI."), (r"sh-awd", "SH-AWD — повний привід Honda/Acura, що може передавати більше тяги на зовнішнє заднє колесо в повороті."),
              (r"allgrip", "ALLGRIP — повний привід Suzuki."), (r"q4", "Q4 — повний привід Alfa Romeo / Maserati.")]

ASSIST_HINTS: dict[str, Hint] = {
    "AEB": {"title": "Автоматичне гальмування (AEB)", "facts": [], "label": "AEB",
            "text": "Камера чи радар стежать за дорогою попереду. Якщо водій не реагує на перешкоду (авто, пішохода), "
                    "система спершу попереджає, а потім гальмує сама. Один із найкорисніших асистентів: допомагає уникнути "
                    "зіткнення ззаду або зменшити його наслідки."},
    "LKA": {"title": "Утримання смуги (LKA)", "facts": [], "label": "LKA",
            "text": "Камера бачить дорожню розмітку. Якщо авто без увімкненого поворотника з’їжджає зі смуги, кермо м’яко "
                    "підрулює назад (або вібрує). Це не автопілот: руки мають бути на кермі, а на стертій розмітці й снігу система не працює."},
    "ACC": {"title": "Адаптивний круїз-контроль (ACC)", "facts": [], "label": "ACC",
            "text": "Тримає задану швидкість, а радар стежить за авто попереду: якщо воно сповільнюється, ваше теж гальмує й "
                    "тримає дистанцію, а потім знову розганяється. З автоматичною коробкою часто вміє зупинятися й рушати в заторі."},
    "BSM": {"title": "Контроль сліпих зон (BSM)", "facts": [], "label": "BSM",
            "text": "Радари в задньому бампері помічають авто в «мертвій зоні», якої не видно в дзеркалах, і в дзеркалі "
                    "загоряється значок. Корисно при перестроюванні на трасі."},
    "RCTA": {"title": "Попередження при виїзді заднім ходом (RCTA)", "facts": [], "label": "RCTA",
             "text": "Коли виїжджаєте заднім ходом з паркування, радари бачать авто, що наближаються збоку, і подають сигнал — "
                     "навіть якщо їх закривають сусідні машини."},
}


def explain_drive(c: dict[str, Any]) -> Hint | None:
    d = _DRIVE_TEXT.get(c.get("drive") or "")
    if not d:
        return None
    n, facts = f"{c.get('name') or ''}".lower(), []
    if c.get("drive") == "AWD":
        if c.get("fuel") == "electric":
            facts.append("Два (або більше) електромотори — по одному на кожну вісь; електроніка миттєво розподіляє тягу між ними.")
        elif "e-four" in n or (c.get("fuel") == "hybrid" and c.get("brand") in ("Toyota", "Lexus")):
            facts.append("E-Four — задні колеса крутить окремий електромотор, механічного вала до задньої осі немає.")
        elif c.get("brand") == "Subaru":
            facts.append("Subaru — постійний симетричний повний привід: усі колеса тягнуть завжди, а не лише при буксуванні.")
        facts += [fact for pat, fact in _AWD_NAMES if re.search(pat, n)][:1]
        if not facts:
            facts.append("У більшості сучасних кросоверів задня вісь підключається автоматично муфтою, коли передні колеса "
                         "починають буксувати; постійний повний привід працює завжди.")
    return {"title": d[0], "text": d[1], "facts": facts, "label": d[0]}


def explain_all(c: dict[str, Any]) -> dict[str, Any]:
    return {"transmission": explain_transmission(c), "engine": explain_engine(c), "generation": explain_generation(c),
            "body": explain_body(c), "drive": explain_drive(c),
            "assists": {a: ASSIST_HINTS[a] for a in c.get("assists") or [] if a in ASSIST_HINTS}}


# ── brands, models and generations ───────────────────────────────────────────────────────────────────────
# Facts counted from the catalogue itself, plus Wikidata (app/seed/wiki_facts.json, scripts/wiki_facts.py):
# a brand's founding, founders, owner and headquarters; a model's predecessor, successor, designer and plants.

import json as _json  # noqa: E402
import statistics as _st  # noqa: E402
from functools import lru_cache as _lru  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

_SEED = _Path(__file__).resolve().parent.parent / "seed"
_FUEL_NAME = {"petrol": "бензин", "diesel": "дизель", "hybrid": "гібрид", "electric": "електро", "hydrogen": "водень"}
_BODY_NAME = {"sedan": "седан", "liftback": "ліфтбек", "crossover": "кросовер", "hatch": "хетчбек", "wagon": "універсал",
              "minivan": "мінівен", "van": "фургон", "pickup": "пікап", "coupe": "купе", "cabrio": "кабріолет"}
_TRANS_NAME = {"auto": "автомат", "robot": "робот", "cvt": "варіатор", "manual": "механіка", "reducer": "редуктор"}
_DRIVE_NAME = {"FWD": "передній", "RWD": "задній", "AWD": "повний"}


@_lru(maxsize=1)
def _seed() -> tuple[dict, dict, dict]:
    m = _json.loads((_SEED / "models.json").read_text())
    brands = {b["name"]: b for b in m["brands"]}
    models = {(x["brand"], x["name"]): x for x in m["models"]}
    f = _SEED / "wiki_facts.json"
    wiki = _json.loads(f.read_text()) if f.exists() else {"brands": {}, "models": {}}
    hand = _json.loads((_SEED / "brand_facts.json").read_text())
    for name, h in ((k, v) for k, v in hand.items() if not k.startswith("_")):  # hand-compiled facts fill what Wikidata lacks
        w = wiki["brands"].setdefault(name, {})
        if h.get("founded") and not w.get("P571"):
            w["P571"] = [{"value": str(h["founded"])}]
        if h.get("founders") and not w.get("P112"):
            w["P112"] = [{"uk": x} for x in h["founders"]]
        if h.get("hq") and not w.get("P159"):
            w["P159"] = [{"uk": h["hq"]}]
        if h.get("owner") and not (w.get("P749") or w.get("P127")):
            w["P749"] = [{"uk": h["owner"]}]
        if h.get("closed") and not w.get("P576"):
            w["P576"] = [{"value": str(h["closed"])}]
            w["closed_make"] = True
        if h.get("note"):
            w["note"] = h["note"]
    return brands, models, wiki


def _cap(t: str) -> str:
    return t[:1].upper() + t[1:]


def _years(a: int | None, b: int | None, now: bool) -> str:
    if not a:
        return ""
    return f"з {a} року" if now else (f"{a}–{b}" if b and b != a else f"{a}")


def _lbl(e: dict) -> str | None:
    return e.get("uk") or e.get("en") or e.get("value")


def _labels(entries: list[dict] | None, n: int = 3) -> list[str]:
    return [x for x in dict.fromkeys(_lbl(e) for e in entries or []) if x][:n]


def _rng(vals: list[float], fmt=lambda v: f"{v:.0f}") -> str | None:
    v = [x for x in vals if x is not None]
    if not v:
        return None
    lo, hi = min(v), max(v)
    return fmt(lo) if lo == hi else f"{fmt(lo)}–{fmt(hi)}"


def _l(v: float) -> str:
    return f"{v / 1000:.1f}".replace(".", ",")


def _uniq(xs, names: dict) -> list[str]:
    c: dict[str, int] = {}
    for x in xs:
        if x in names:
            c[names[x]] = c.get(names[x], 0) + 1
    return [k for k, _ in sorted(c.items(), key=lambda kv: -kv[1])]


def _segment(body: str | None, length: float | None) -> str | None:
    """Rough class by body length (the European A–F segments; crossovers by size)."""
    if not length:
        return None
    if body == "crossover":
        return ("малий кросовер" if length < 4250 else "компактний кросовер" if length < 4650
                else "середньорозмірний кросовер" if length < 4900 else "повнорозмірний позашляховик")
    if body in ("sedan", "liftback", "hatch", "wagon"):
        seg = ("A — міні" if length < 3700 else "B — малий клас" if length < 4150 else "C — гольф-клас" if length < 4550
               else "D — середній клас" if length < 4850 else "E — бізнес-клас" if length < 5100 else "F — представницький")
        return f"клас {seg}"
    return None


def build_context(cars: list[dict[str, Any]]) -> dict[str, Any]:
    """Catalogue groups the brand, model and generation hints are counted from (cached by the caller)."""
    by_brand: dict[str, list] = {}
    by_model: dict[tuple, list] = {}
    by_gen: dict[tuple, list] = {}
    for c in cars:
        by_brand.setdefault(c["brand"], []).append(c)
        by_model.setdefault((c["brand"], c["model"]), []).append(c)
        by_gen.setdefault((c["brand"], c["model"], c["generation"]), []).append(c)
    gens: dict[tuple, list] = {}
    for (b, m, g), cs in by_gen.items():
        y0 = min((c["year_from"] for c in cs if c.get("year_from")), default=None)
        now = any(c.get("in_production") or (c.get("year_from") and not c.get("year_to")) for c in cs)
        y1 = None if now else max((c["year_to"] for c in cs if c.get("year_to")), default=None)
        gens.setdefault((b, m), []).append({"name": g, "from": y0, "to": y1, "now": now, "cars": cs})
    for v in gens.values():
        v.sort(key=lambda x: (x["from"] or 0, x["name"]))
    return {"brand": by_brand, "model": by_model, "gens": gens, "hints": {}}


def _mech_facts(cs: list[dict]) -> list[str]:
    facts = []
    fuels = _uniq((c.get("fuel") for c in cs), _FUEL_NAME)
    disp = _rng([c.get("displacement") for c in cs if c.get("fuel") != "electric"], _l)
    hp = _rng([c.get("hp") for c in cs])
    if fuels or hp:
        t = "Двигуни: " + ", ".join(fuels) + (f"; {disp} л" if disp else "") + (f"; {hp} к.с." if hp else "")
        facts.append(t if t.endswith(".") else t + ".")
    tr, dr = _uniq((c.get("trans_type") for c in cs), _TRANS_NAME), _uniq((c.get("drive") for c in cs), _DRIVE_NAME)
    if tr or dr:
        facts.append("Коробки: " + ", ".join(tr) + (f" · привід: {', '.join(dr)}" if dr else "") + ".")
    return facts


def explain_brand(brand: str, ctx: dict) -> Hint | None:
    key = ("b", brand)
    if key in ctx["hints"]:
        return ctx["hints"][key]
    brands, models, wiki = _seed()
    b, w = brands.get(brand, {}), wiki["brands"].get(brand, {})
    parts = []
    if b.get("country"):
        parts.append(f"Країна: {b['country']}.")
    if b.get("alias"):
        parts.append(f"Також відома як {b['alias']}.")
    founded = next((e["value"][:4] for e in w.get("P571", []) if e.get("value")), None)
    founders = _labels(w.get("P112"), 6)
    if founded or founders:
        many = len(founders) > 1 or (founders and founders[0].split()[0] in ("викладачі", "брати", "іспанські"))
        who = f"засновник{'и' if many else ''} — {', '.join(founders)}" if founders else ""
        parts.append((f"Заснована у {founded} році" + (f"; {who}" if who else "") if founded else _cap(who)) + ".")
    hq = _labels(w.get("P159"), 1)
    if hq:
        parts.append(f"Штаб-квартира — {hq[0]}.")
    owner = _labels(w.get("P749"), 1) or _labels(w.get("P127"), 1)
    if owner and owner[0] != brand:
        status = owner[0].startswith(("самостійна", "державна", "приватн", "сімейна", "компанія"))
        parts.append(f"{_cap(owner[0])}." if status else f"Належить: {owner[0]}.")
    gone = next((e["value"][:4] for e in w.get("P576", []) if e.get("value")), None)
    if gone:
        parts.append(f"Марку закрито в {gone} році." if w.get("closed_make") else
                     f"Компанія припинила існування в {gone} році (марка могла перейти іншому власнику).")
    if w.get("note"):
        parts.append(w["note"])
    ms = [m for (bb, _), m in models.items() if bb == brand]
    cs = ctx["brand"].get(brand, [])
    facts = []
    if ms:
        now = sum(1 for m in ms if not m.get("year_to"))
        facts.append(f"Моделей з 1990 року: {len(ms)}, з них випускаються зараз: {now}.")
    if cs:
        facts.append(f"У каталозі {len(cs)} модифікацій {len({c['model'] for c in cs})} моделей з характеристиками.")
        bodies = _uniq((c.get("body") for c in cs), _BODY_NAME)[:4]
        if bodies:
            facts.append("Найчастіші кузови: " + ", ".join(bodies) + ".")
        ev, hy = sum(c.get("fuel") == "electric" for c in cs), sum(c.get("fuel") == "hybrid" for c in cs)
        if ev or hy:
            facts.append("Є " + " і ".join(x for x in (f"електромобілі ({ev} модиф.)" if ev else "", f"гібриди ({hy} модиф.)" if hy else "") if x) + ".")
        hp = _rng([c.get("hp") for c in cs])
        if hp:
            facts.append(f"Потужність у каталозі: {hp} к.с.")
        rel = {}
        for c in cs:
            if c.get("reliability") is not None:
                rel.setdefault(c["model"], []).append(c["reliability"])
        rel = {m: _st.mean(v) for m, v in rel.items() if len(v) >= 2}
        if len(rel) >= 3:
            top = max(rel, key=rel.get)
            facts.append(f"Найвищий індекс надійності серед моделей: {top} ({rel[top]:.0f}/100).")
    if w.get("q"):
        facts.append("Дані про компанію — Wikidata.")
    h = {"title": brand, "text": " ".join(parts) or "Автомобільна марка.", "facts": facts, "label": brand} if parts or facts else None
    ctx["hints"][key] = h
    return h


def explain_model(brand: str, model: str, ctx: dict) -> Hint | None:
    key = ("m", brand, model)
    if key in ctx["hints"]:
        return ctx["hints"][key]
    _, models, wiki = _seed()
    m, w = models.get((brand, model), {}), wiki["models"].get(f"{brand}|{model}", {})
    cs = ctx["model"].get((brand, model), [])
    gens = ctx["gens"].get((brand, model), [])
    lens = [c["length"] for c in cs if c.get("length")]
    body = m.get("body") or (cs[0]["body"] if cs else None)
    seg = _segment(body, _st.median(lens) if lens else None)
    y0 = m.get("year_from") or min((g["from"] for g in gens if g["from"]), default=None)
    now = (not m.get("year_to")) if m else any(g["now"] for g in gens)
    y1 = m.get("year_to") or max((g["to"] or 0 for g in gens), default=None)
    bn = _BODY_NAME.get(body or "")
    text = _cap(", ".join(x for x in (seg, bn if not (seg and bn and (bn.split()[-1] in seg or "позашляховик" in seg)) else "") if x))
    yrs = _years(y0, y1, now)
    text = (text + ("; " if text else "") + (f"випускається {yrs}" if now else f"випускалася {yrs}") if yrs else text) + "."
    if text == ".":
        text = "Модель автомобіля."
    if m.get("alias"):
        text += f" В інших країнах — {m['alias']}."
    if m.get("years_note"):
        text += f" {m['years_note'].rstrip('.')}."
    facts = []
    if gens:
        listing = "; ".join(f"{g['name']} ({_years(g['from'], g['to'], g['now']) or '—'})" for g in gens[-5:])
        more = " (останні п’ять)" if len(gens) > 5 else ""
        facts.append(f"Поколінь у каталозі: {len(gens)}" + (f"{more} — {listing}" if len(gens) > 1 else "") + ".")
    facts += _mech_facts(cs)
    rel = [c["reliability"] for c in cs if c.get("reliability") is not None]
    ncap = max((c["ncap"] for c in cs if c.get("ncap")), default=None)
    if rel or ncap:
        facts.append(_cap(" · ".join(x for x in (f"надійність у середньому {_st.mean(rel):.0f}/100" if rel else "",
                                                  f"Euro NCAP до {ncap}★" if ncap else "") if x)) + ".")
    pre, nxt = _labels(w.get("P1365"), 2), _labels(w.get("P1366"), 2)
    if pre or nxt:
        facts.append(_cap(" · ".join(x for x in (f"попередник: {', '.join(pre)}" if pre else "", f"наступник: {', '.join(nxt)}" if nxt else "") if x)) + ".")
    des = _labels(w.get("P287"), 2)
    if des:
        facts.append(f"Дизайн: {', '.join(des)}.")
    plants = _labels(w.get("P1071"), 4)
    if plants:
        facts.append(f"Де збирали/збирають: {', '.join(plants)}.")
    h = {"title": f"{brand} {model}", "text": text, "facts": facts, "label": model}
    ctx["hints"][key] = h
    return h


def _gen_stats(brand: str, model: str, gen: str, ctx: dict) -> list[str]:
    gens = ctx["gens"].get((brand, model), [])
    i = next((k for k, g in enumerate(gens) if g["name"] == gen), None)
    if i is None:
        return []
    g, facts = gens[i], []
    yrs = _years(g["from"], g["to"], g["now"])
    if yrs:
        facts.append(f"Роки випуску: {yrs}" + (f" · {_ORD.get(i + 1, str(i + 1))} з {len(gens)} поколінь {model} у каталозі" if len(gens) > 1 else "") + ".")
    nb = []
    if i > 0:
        p = gens[i - 1]
        nb.append(f"попереднє — {p['name']} ({_years(p['from'], p['to'], p['now']) or '—'})")
    if i + 1 < len(gens):
        n = gens[i + 1]
        nb.append(f"наступне — {n['name']} ({_years(n['from'], n['to'], n['now']) or '—'})")
    if nb:
        facts.append(_cap("; ".join(nb)) + ".")
    cs = g["cars"]
    facts.append(f"Модифікацій у каталозі: {len(cs)}.")
    facts += _mech_facts(cs)
    if i > 0:
        a = [c["length"] for c in gens[i - 1]["cars"] if c.get("length")]
        b = [c["length"] for c in cs if c.get("length")]
        if a and b:
            d = round(_st.median(b) - _st.median(a))
            if abs(d) >= 20:
                facts.append(f"Кузов {'довший' if d > 0 else 'коротший'} за попереднє покоління приблизно на {abs(d)} мм.")
        ra = [c["reliability"] for c in gens[i - 1]["cars"] if c.get("reliability") is not None]
        rb = [c["reliability"] for c in cs if c.get("reliability") is not None]
        if ra and rb:
            d = _st.mean(rb) - _st.mean(ra)
            facts.append(f"Індекс надійності {_st.mean(rb):.0f}/100" + (f" — {'вищий' if d > 0 else 'нижчий'} за попереднє покоління ({_st.mean(ra):.0f})." if abs(d) >= 3 else ", як у попереднього покоління."))
    ncap = max((c["ncap"] for c in cs if c.get("ncap")), default=None)
    if ncap:
        yr = next((c.get("ncap_year") for c in cs if c.get("ncap") == ncap), None)
        facts.append(f"Euro NCAP: {ncap}★" + (f" ({yr})" if yr else "") + ".")
    return facts


def explain_all_ctx(c: dict[str, Any], ctx: dict | None) -> dict[str, Any]:
    """explain_all plus the brand, model and generation facts counted from the catalogue."""
    out = explain_all(c)
    if ctx is None:
        return out
    out["brand"] = explain_brand(c["brand"], ctx)
    out["model"] = explain_model(c["brand"], c["model"], ctx)
    key = ("g", c["brand"], c["model"], c["generation"])
    if key not in ctx["hints"]:
        g = out["generation"]
        if g:
            g = {**g, "title": f"{c['brand']} {c['model']} {c['generation']}",
                 "facts": _gen_stats(c["brand"], c["model"], c["generation"], ctx) + g["facts"]}
        ctx["hints"][key] = g
    out["generation"] = ctx["hints"][key]
    return out
