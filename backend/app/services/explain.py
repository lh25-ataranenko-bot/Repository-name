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
    text = ("Покоління — це версія моделі, що випускається кілька років без докорінних змін. Потім виходить нове "
            "покоління з іншим кузовом і технікою, тож Camry 2012 і Camry 2020 — фактично різні автомобілі.")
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
