"""Turns a natural-language request into catalogue filters.

Rule-based on purpose: every recognised token is shown back to the user, and
nothing outside the database is suggested. An LLM can replace this module later
behind the same function signature.
"""

import re
from typing import Any

from .scoring import PRESETS


WORDS = {"два": 2, "двоє": 2, "три": 3, "троє": 3, "чотири": 4, "четверо": 4, "п'ять": 5, "пятеро": 5, "п'ятеро": 5,
         "шість": 6, "шестеро": 6, "сім": 7, "семеро": 7, "вісім": 8, "восьмеро": 8, "дев'ять": 9, "дев'ятеро": 9}


def parse_query(text: str, usd_rate: float) -> dict[str, Any]:
    q = (text or "").lower().replace("’", "'").replace("ʼ", "'")
    f: dict[str, Any] = {}
    tags: list[str] = []

    money = r"(\d[\d\s.,]*)\s*(тис\.?|тисяч|k|к)?\s*(\$|дол|usd|у\.о|грн|€|євро)?"
    # the amount after "до", "за", "бюджет" first: in "мазда 6 до 15 тисяч" the 6 is a model
    m = re.search(r"(?:до|за|бюджет|max|макс)\s*" + money, q) or re.search(money, q)
    if m and re.search(r"до|бюджет|за|max|макс|\$|тис|дол|грн", q):
        n = float(m.group(1).replace(" ", "").replace(",", "."))
        if m.group(2) or n < 300:
            n *= 1000
        if m.group(3) and m.group(3).startswith("грн"):
            n /= usd_rate
        if n >= 1000:
            f["max_price"] = round(n)
            tags.append(f"бюджет до ${f['max_price']:,}".replace(",", " "))

    for pattern, value, tag in [
        (r"дизел", "diesel", "дизель"), (r"гібрид|hybrid", "hybrid", "гібрид"),
        (r"електр|\bev\b", "electric", "електро"), (r"водн|водород|hydrogen|fcev", "hydrogen", "водень"), (r"бензин", "petrol", "бензин"),
    ]:
        if re.search(pattern, q):
            f["fuel"] = value
            tags.append(tag)
            break
    if re.search(r"механік|мкп|ручн", q):
        f["trans"] = "manual"
        tags.append("механіка")
    elif re.search(r"автомат|акп|робот|dsg|варіатор|cvt", q):
        f["trans"] = "automatic"
        tags.append("автоматична КПП")
    if re.search(r"повн|4x4|4х4|awd|4wd|позашлях", q):
        f["drive"] = "AWD"
        tags.append("повний привід")
    for pattern, value, tag in [
        (r"кросовер|позашляхов|suv|паркетник", "crossover", "кросовер"), (r"седан", "sedan", "седан"),
        (r"хетчбек|хечбек", "hatch", "хетчбек"), (r"ліфтбек", "liftback", "ліфтбек"), (r"універсал", "wagon", "універсал"),
        (r"мінівен|мінівэн|мікроавтобус", "minivan", "мінівен"), (r"фургон|вантажопас|комерційн", "van", "фургон"),
        (r"пікап|пикап", "pickup", "пікап"),
    ]:
        if re.search(pattern, q):
            f["body"] = value
            tags.append(tag)
            break

    # how many people: «8 чоловік», «сім осіб», «7-місний». The catalogue has no seat count, so the number picks
    # the body that seats that many (8+: a minivan) and says so, rather than promising an exact seat filter.
    people = None
    pm = re.search(r"(\d{1,2}|" + "|".join(WORDS) + r")\s*-?\s*(?:чол|люд|ос[іо]б|пасаж|місн|місц|мест|сидін|seat)", q)
    if pm:
        w = pm.group(1)
        people = int(w) if w.isdigit() else WORDS[w]
    elif re.search(r"семиміс|7\s*-?\s*міс", q):
        people = 7
    if people and 2 <= people <= 20:
        if people >= 8 and "body" not in f:
            f["body"] = "minivan"
            tags.append(f"{people} людей: мінівен")
        elif people >= 6:
            tags.append(f"{people} людей: мінівен або великий кросовер з третім рядом")
        else:
            tags.append(f"{people} людей: підійде звичайний салон")

    preset = None
    for pattern, key in [
        (r"сім'?[яїюєе]|сімь|сімей|семь|семей|діт|дитин|people|family", "family"), (r"міст|міськ", "city"), (r"трас|далек", "highway"),
        (r"динам|швидк|активн|спорт", "sport"), (r"економ|дешев|мало витрат|мінімальн", "budget"),
    ]:
        if re.search(pattern, q):
            preset = key
            tags.append("пріоритет: " + PRESETS[key]["name"].lower())
            break
    if preset is None and people and people >= 5:
        preset = "family"
        tags.append("пріоритет: " + PRESETS["family"]["name"].lower())
    return {"filters": f, "preset": preset, "tags": tags}
