"""Official hryvnia exchange rates of the National Bank of Ukraine (NBU).

The NBU publishes the official rate for each banking day through a free open-data API
(https://bank.gov.ua/ua/open-data/api-dev), no key needed. Rates are fetched at most once
per `fx_refresh_minutes` and kept in memory; when the NBU cannot be reached the last good
rates stay in use, and before the first success the configured defaults are used. The
response says which of these it is, so a page never shows a stale rate as today's.
"""

import json
import threading
import time
import urllib.request
from datetime import datetime, timezone
from typing import Any

from ..config import get_settings

NBU_URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"

_lock = threading.Lock()
_state: dict[str, Any] = {"rates": None, "fetched": 0.0, "tried": 0.0}


def _fetch(timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(NBU_URL, headers={"User-Agent": "AutoWise/1.0 (exchange rates)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https host)
        rows = json.loads(r.read().decode("utf-8"))
    by = {row.get("cc"): row for row in rows if isinstance(row, dict)}
    usd, eur = by.get("USD"), by.get("EUR")
    if not usd or not eur or not 1 < float(usd["rate"]) < 1000 or not 1 < float(eur["rate"]) < 1000:
        raise ValueError("NBU response without USD/EUR rates")
    return {"usd_uah": round(float(usd["rate"]), 4), "eur_uah": round(float(eur["rate"]), 4),
            "date": datetime.strptime(usd["exchangedate"], "%d.%m.%Y").date().isoformat()}


def refresh() -> bool:
    """Fetch the NBU rates now; True on success. Failures keep the last good rates."""
    try:
        got = _fetch(get_settings().fx_timeout)
    except Exception:  # noqa: BLE001 — network or format problem
        return False
    with _lock:
        _state.update(rates=got, fetched=time.time())
    return True


def rates() -> dict[str, Any]:
    """{usd_uah, eur_uah, date, source, checked_at}: source "nbu" for the official rates, "default" otherwise.
    A due refresh runs in a background thread, so no request waits for the NBU."""
    s = get_settings()
    now = time.time()
    with _lock:
        due = s.fx_online and now - _state["fetched"] > s.fx_refresh_minutes * 60 and now - _state["tried"] > 120
        if due:
            _state["tried"] = now
        got, fetched = _state["rates"], _state["fetched"]
    if due:
        threading.Thread(target=refresh, daemon=True, name="fx-refresh").start()
    if got:
        return {**got, "source": "nbu", "checked_at": datetime.fromtimestamp(fetched, timezone.utc).isoformat(timespec="seconds")}
    return {"usd_uah": s.usd_rate, "eur_uah": s.eur_rate, "date": None, "source": "default", "checked_at": None}


def reset() -> None:
    """Forget cached rates (tests)."""
    with _lock:
        _state.update(rates=None, fetched=0.0, tried=0.0)
