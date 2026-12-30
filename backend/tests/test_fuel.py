from datetime import date

from app.services import fuel
from app.services.calc import Env

PAGE = ('<div class="azs24 azs24--card"><div class="azs24__head"><span class="azs24__title">Ціни на пальне в Україні</span>'
        '<span class="azs24__basis">середня</span></div><ul class="azs24__list">'
        '<li class="azs24__row"><span class="azs24__fuel">А-95</span><span class="azs24__delta is-down">▼ 5,95</span>'
        '<span class="azs24__price azs24-num">74,37<i>₴</i></span></li>'
        '<li class="azs24__row"><span class="azs24__fuel">А-95+</span><span class="azs24__price azs24-num">78,18<i>₴</i></span></li>'
        '<li class="azs24__row"><span class="azs24__fuel">ДП</span><span class="azs24__price azs24-num">86,76<i>₴</i></span></li>'
        '<li class="azs24__row"><span class="azs24__fuel">Газ</span><span class="azs24__price azs24-num">54,49<i>₴</i></span></li></ul>'
        '<div class="azs24__foot"><span class="azs24__when"><i class="azs24__dot"></i>30 грудня</span>'
        '<a class="azs24__brand" href="https://azs24.com.ua/">АЗС24</a></div></div>')


class _Resp:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, n=-1): return self.body


def test_parse_informer():
    got = fuel.parse(PAGE, today=date(2026, 12, 30))
    assert got == {"petrol": 74.37, "petrol_premium": 78.18, "diesel": 86.76, "lpg": 54.49, "date": "2026-12-30"}
    assert fuel.parse(PAGE, today=date(2027, 1, 2))["date"] == "2026-12-30"  # the date carries no year


def test_parse_rejects_wrong_pages():
    import pytest
    for bad in (PAGE.replace("середня", "мінімальна"), PAGE.replace("74,37", "7,37"), "<p>maintenance</p>"):
        with pytest.raises(ValueError):
            fuel.parse(bad)


def test_prices_used_in_costs(client, monkeypatch):
    fuel.reset()
    assert client.get("/api/fuel").json()["source"] == "default"
    monkeypatch.setattr(fuel.urllib.request, "urlopen", lambda req, timeout: _Resp(PAGE.encode()))
    assert fuel.refresh()
    r = client.get("/api/fuel").json()
    assert r["source"] == "azs24" and r["petrol"] == 74.37 and r["diesel"] == 86.76 and r["source_name"] == "АЗС24"
    assert Env.default().petrol == 74.37 and client.get("/api/meta").json()["env"]["diesel"] == 86.76
    monkeypatch.setattr(fuel.urllib.request, "urlopen", lambda req, timeout: (_ for _ in ()).throw(OSError("down")))
    assert not fuel.refresh()
    assert client.get("/api/fuel").json()["petrol"] == 74.37  # the last good prices stay
    fuel.reset()


def test_electricity_modes():
    from app.services import fuel
    e = fuel.electricity()
    by = {m["id"]: m["kwh"] for m in e["modes"]}
    assert by["home"] == 4.32 and by["night"] == 2.16 and by["public"] > by["mixed"] > by["home"]
    assert e["tariff_until"] == "2027-04-30" and e["default"] == "home"
