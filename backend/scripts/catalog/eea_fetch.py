"""Вивантажує згруповані дані бази CO2 нових авто ЄС (EEA DiscoData) у CSV.

Використання:
    python3 eea_fetch.py OUT.csv [FROM_YEAR]

Групує реєстрації за роком, маркою, комерційною назвою, паливом, об'ємом і потужністю, щоб
отримати перелік модифікацій без завантаження сирих файлів на гігабайти. Перед вивантаженням
читає один рядок таблиці й підлаштовується під назви колонок (у різних випусках вони різняться
регістром).
"""
import csv
import json
import sys
import time
import urllib.parse
import urllib.request

API = "https://discodata.eea.europa.eu/sql"
TABLE = "[CO2Emission].[latest].[co2cars]"
PAGE = 10000


def sql(query, page=1, hits=PAGE):
    url = API + "?" + urllib.parse.urlencode({"query": query, "p": page, "nrOfHits": hits})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return json.load(r)["results"]
        except Exception as e:  # сервіс буває перевантажений: повторюємо з паузою
            if attempt == 4:
                raise
            print("retry:", e, file=sys.stderr)
            time.sleep(20 * (attempt + 1))


def main(out, since="2010"):
    cols = {c.lower(): c for c in sql(f"SELECT TOP 1 * FROM {TABLE}", hits=1)[0]}
    pick = lambda *names: next(cols[n] for n in names if n in cols)
    year, mk, cn, ft = pick("year"), pick("mk", "mh"), pick("cn"), pick("ft")
    ec, ep = pick("ec (cm3)", "ec"), pick("ep (kw)", "ep")
    co2 = pick("ewltp (g/km)", "ewltp", "e (g/km)")
    z = cols.get("z (wh/km)") or cols.get("z")
    r = pick("r")
    q = (f"SELECT [{year}] AS year, UPPER([{mk}]) AS make, UPPER([{cn}]) AS name, LOWER([{ft}]) AS fuel, "
         f"[{ec}] AS cc, [{ep}] AS kw, AVG([{co2}]) AS co2"
         + (f", AVG([{z}]) AS wh" if z else ", NULL AS wh")
         + f", SUM([{r}]) AS regs FROM {TABLE} WHERE [{year}] >= {int(since)} "
         f"GROUP BY [{year}], UPPER([{mk}]), UPPER([{cn}]), LOWER([{ft}]), [{ec}], [{ep}] "
         f"HAVING SUM([{r}]) >= 20 ORDER BY year, make, name")
    rows, page = [], 1
    while True:
        part = sql(q, page)
        rows += part
        print(f"page {page}: {len(part)}", file=sys.stderr)
        if len(part) < PAGE:
            break
        page += 1
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["year", "make", "name", "fuel", "cc", "kw", "co2", "wh", "regs"])
        w.writeheader()
        w.writerows(rows)
    print(f"rows {len(rows)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
