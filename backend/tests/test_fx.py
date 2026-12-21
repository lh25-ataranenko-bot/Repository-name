import json

from app.config import get_settings
from app.services import fx


class _Resp:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.body


NBU = json.dumps([
    {"r030": 840, "txt": "Долар США", "rate": 42.1234, "cc": "USD", "exchangedate": "21.12.2026"},
    {"r030": 978, "txt": "Євро", "rate": 49.0071, "cc": "EUR", "exchangedate": "21.12.2026"},
    {"r030": 985, "txt": "Злотий", "rate": 11.5, "cc": "PLN", "exchangedate": "21.12.2026"},
]).encode()


def test_default_rates_until_nbu_answers(client):
    fx.reset()
    r = client.get("/api/fx").json()
    assert r["source"] == "default" and r["usd_uah"] == get_settings().usd_rate and r["date"] is None


def test_official_nbu_rates_replace_defaults_everywhere(client, monkeypatch):
    fx.reset()
    monkeypatch.setattr(fx.urllib.request, "urlopen", lambda req, timeout: _Resp(NBU))
    assert fx.refresh()
    r = client.get("/api/fx").json()
    assert (r["usd_uah"], r["eur_uah"], r["date"], r["source"]) == (42.1234, 49.0071, "2026-12-21", "nbu")
    assert client.get("/api/meta").json()["fx"]["usd_uah"] == 42.1234
    from app.services.calc import Env
    assert Env.default().rate == 42.1234  # running costs in dollars use the same rate
    fx.reset()


def test_failed_refresh_keeps_last_good_rates(client, monkeypatch):
    fx.reset()
    monkeypatch.setattr(fx.urllib.request, "urlopen", lambda req, timeout: _Resp(NBU))
    fx.refresh()

    def down(req, timeout):
        raise OSError("network down")
    monkeypatch.setattr(fx.urllib.request, "urlopen", down)
    assert not fx.refresh()
    assert client.get("/api/fx").json()["usd_uah"] == 42.1234
    monkeypatch.setattr(fx.urllib.request, "urlopen", lambda req, timeout: _Resp(b'[{"cc":"USD","rate":0}]'))
    assert not fx.refresh()  # nonsense answers are ignored
    assert client.get("/api/fx").json()["usd_uah"] == 42.1234
    fx.reset()
