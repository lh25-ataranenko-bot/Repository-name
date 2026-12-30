"""Average retail fuel prices in Ukraine from АЗС24 (azs24.com.ua).

АЗС24 averages the prices that filling-station networks publish (updated every few hours; network
summaries once a working day). Its own averages are licensed CC BY 4.0, and its terms allow
automatic download through the interfaces it provides; we use the free informer
(https://azs24.com.ua/informer/, "?format=html", average prices for the whole country), which needs
no key. Pages that use the prices must name the source: «Джерело: АЗС24 (azs24.com.ua)».

Prices are fetched at most once per `fuel_refresh_minutes` and kept in memory, like the NBU rates
(services/fx.py): when АЗС24 cannot be reached the last good prices stay in use, and before the
first success the configured defaults are used. The response says which of these it is.
"""

import html
import re
import threading
import time
import urllib.request
from datetime import date, datetime, timezone
from typing import Any

from ..config import get_settings

SOURCE_NAME = "АЗС24"
SOURCE_URL = "https://azs24.com.ua/"
INFORMER_URL = "https://azs24.com.ua/api/ceny.php?format=html&type=card&price=avg&scope=country"
USER_AGENT = "AutoWise/1.0 (average fuel prices; source credited as AZS24 azs24.com.ua, CC BY 4.0)"

# informer label → our key
LABELS = {"А-95": "petrol", "А-95+": "petrol_premium", "ДП": "diesel", "Газ": "lpg"}
MONTHS = {"січня": 1, "лютого": 2, "березня": 3, "квітня": 4, "травня": 5, "червня": 6, "липня": 7, "серпня": 8,
          "вересня": 9, "жовтня": 10, "листопада": 11, "грудня": 12}
# a price outside this range (UAH per litre) means the page changed, not the market
SANE = (15.0, 400.0)

_lock = threading.Lock()
_state: dict[str, Any] = {"prices": None, "fetched": 0.0, "tried": 0.0}


def _num(s: str) -> float:
    return float(s.replace("\u00a0", "").replace(" ", "").replace(",", "."))


def parse(page: str, today: date | None = None) -> dict[str, Any]:
    """Prices and date from the informer's HTML. Raises ValueError when the layout is not recognised."""
    basis = re.search(r'class="azs24__basis">([^<]*)<', page)
    if basis and "серед" not in basis.group(1):  # «мінімальна»: not what the cost figures need
        raise ValueError("informer shows minimum prices, not averages")
    out: dict[str, Any] = {}
    for label, price in re.findall(
            r'class="azs24__fuel">([^<]+)</span>.*?class="azs24__price[^"]*">\s*([\d\s\u00a0]+[.,]\d+)', page, flags=re.S):
        key = LABELS.get(html.unescape(label).strip())
        if key and key not in out:
            value = _num(price)
            if not SANE[0] < value < SANE[1]:
                raise ValueError(f"implausible price {value} for {label}")
            out[key] = round(value, 2)
    if "petrol" not in out or "diesel" not in out:
        raise ValueError("informer without A-95 or diesel prices")
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>", "", page, flags=re.S))))
    m = re.search(r"\b(\d{1,2}) (" + "|".join(MONTHS) + r")\b", text)
    if m:
        today = today or date.today()
        d = date(today.year, MONTHS[m.group(2)], int(m.group(1)))
        if d > today:  # «30 грудня» read on 2 January
            d = date(today.year - 1, d.month, d.day)
        out["date"] = d.isoformat()
    else:
        out["date"] = None
    return out


def _fetch(timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(INFORMER_URL, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https host)
        return parse(r.read(400_000).decode("utf-8", errors="replace"))


def refresh() -> bool:
    """Fetch the prices now; True on success. Failures keep the last good prices."""
    try:
        got = _fetch(get_settings().fuel_timeout)
    except Exception:  # noqa: BLE001 — network or format problem
        return False
    with _lock:
        _state.update(prices=got, fetched=time.time())
    return True


def prices() -> dict[str, Any]:
    """{petrol, diesel, lpg, petrol_premium, date, source, source_name, source_url, checked_at}.
    source is "azs24" for fetched averages, "default" for the configured ones. A due refresh runs in a
    background thread, so no request waits for АЗС24."""
    s = get_settings()
    now = time.time()
    with _lock:
        due = s.fuel_online and now - _state["fetched"] > s.fuel_refresh_minutes * 60 and now - _state["tried"] > 300
        if due:
            _state["tried"] = now
        got, fetched = _state["prices"], _state["fetched"]
    if due:
        threading.Thread(target=refresh, daemon=True, name="fuel-refresh").start()
    if got:
        return {"petrol": got["petrol"], "diesel": got["diesel"], "lpg": got.get("lpg"), "petrol_premium": got.get("petrol_premium"),
                "date": got.get("date"), "source": "azs24", "source_name": SOURCE_NAME, "source_url": SOURCE_URL,
                "checked_at": datetime.fromtimestamp(fetched, timezone.utc).isoformat(timespec="seconds")}
    return {"petrol": s.petrol_uah, "diesel": s.diesel_uah, "lpg": None, "petrol_premium": None, "date": None,
            "source": "default", "source_name": None, "source_url": None, "checked_at": None}


def electricity() -> dict[str, Any]:
    """Electricity prices by where an EV is charged, UAH per kWh. The household tariff is set by the state
    (no feed needed); the public charging price is a dated reference the visitor can replace."""
    s = get_settings()
    home, night, public = s.kwh_uah, s.kwh_night_uah, s.kwh_public_uah
    share = s.kwh_mixed_home_share
    modes = [
        {"id": "home", "label": "Вдома", "kwh": home, "note": "побутовий тариф"},
        {"id": "night", "label": "Вдома вночі", "kwh": night, "note": "двозонний лічильник, 23:00–07:00"},
        {"id": "mixed", "label": "Змішано", "kwh": round(share * home + (1 - share) * public, 2),
         "note": f"{round(share * 100)} % удома, {round((1 - share) * 100)} % на швидких станціях"},
        {"id": "public", "label": "Лише станції", "kwh": public, "note": "швидка зарядка (DC), орієнтовно"},
    ]
    return {"modes": modes, "default": "home", "tariff_until": s.kwh_tariff_until,
            "public_date": s.kwh_public_date, "public_note": "середня ціна швидкої зарядки за оглядами ринку; у різних мереж відрізняється"}


def reset() -> None:
    """Forget cached prices (tests)."""
    with _lock:
        _state.update(prices=None, fetched=0.0, tried=0.0)
