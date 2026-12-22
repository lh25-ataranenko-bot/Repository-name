"""Facts for the brand and model hints, from Wikidata (CC0): app/seed/wiki_facts.json.

    python3 scripts/wiki_facts.py

Uses the plain Wikibase entity API (wbgetentities, 50 items a request), not the query service: one request
at a time, a pause between requests, and when Wikimedia answers "too many requests" it waits as long as it
is asked (or longer after each refusal) and gives up after a few refusals in a row.

Models: the Wikidata item each catalogue model was checked against (models.json "wikidata"): predecessor,
successor, designer, assembly plants. Brands: the item the models name as brand (P1716), else as
manufacturer (P176), kept only when its label matches the brand's name: founding date, founders, parent
company or owner, headquarters, dissolution date.
"""

import collections
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SEED = Path(__file__).resolve().parent.parent / "app" / "seed"
API = "https://commons.wikimedia.org/w/api.php"  # serves Wikidata items through the same Wikibase API
UA = {"User-Agent": "AutoWise-catalogue-build/1.0 (car comparison catalogue; one-off fact import)"}
PAUSE = 8
MODEL_P = ["P1365", "P1366", "P287", "P1071", "P176", "P1716"]
BRAND_P = ["P571", "P112", "P749", "P127", "P159", "P576"]


def call(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2, "maxlag": 5})
    wait = 60
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                data = json.load(r)
            if data.get("error", {}).get("code") == "maxlag":
                print("  server lagging, waiting 30 s", flush=True)
                time.sleep(30)
                continue
            time.sleep(PAUSE)
            return data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            wait = max(wait, int(e.headers.get("retry-after") or 0))
            print(f"  refused ({e.code}), waiting {wait} s", flush=True)
            time.sleep(wait)
            wait *= 2
    sys.exit("Wikimedia keeps refusing; try again later")


def entities(ids: list[str], props: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    ids = sorted(set(ids))
    for i in range(0, len(ids), 50):
        print(f"  {props}: {i}/{len(ids)}", flush=True)
        d = call({"action": "wbgetentities", "ids": "|".join(ids[i:i + 50]), "props": props, "languages": "uk|en"})
        out.update(d.get("entities", {}))
    return out


def claims(e: dict, plist: list[str]) -> dict[str, list[dict]]:
    """Best-rank values of the properties: {"q": id} for items, {"value": "1937-08-28..."} for dates."""
    out: dict[str, list[dict]] = {}
    for p in plist:
        cs = [c for c in e.get("claims", {}).get(p, []) if c.get("rank") != "deprecated"]
        if any(c.get("rank") == "preferred" for c in cs):
            cs = [c for c in cs if c.get("rank") == "preferred"]
        vals = []
        for c in cs:
            dv = c.get("mainsnak", {}).get("datavalue", {})
            v = dv.get("value")
            if dv.get("type") == "wikibase-entityid":
                vals.append({"q": v["id"]})
            elif dv.get("type") == "time":
                vals.append({"value": v["time"].lstrip("+")})
        if vals:
            out[p] = vals
    return out


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def matches(brand: str, labels: dict) -> bool:
    b = norm(brand)
    for lv in labels.values():
        n = norm(lv["value"])
        if b and (n == b or n.startswith(b + " ") or f" {b} " in f" {n} "):
            return True
    return False


def main() -> None:
    seed = json.loads((SEED / "models.json").read_text())
    models = [m for m in seed["models"] if m.get("wikidata")]
    me = entities([m["wikidata"] for m in models], "claims")
    mc = {q: claims(e, MODEL_P) for q, e in me.items()}
    print("models with an item:", len(mc), flush=True)

    # brand: what its models name as brand, else as manufacturer; checked by label below
    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for m in models:
        c = mc.get(m["wikidata"], {})
        for p, w in (("P1716", 3), ("P176", 1)):
            for v in c.get(p, []):
                votes[m["brand"]][v["q"]] += w
    cand = {b: [q for q, _ in c.most_common(3)] for b, c in votes.items()}
    lab = entities([q for qs in cand.values() for q in qs], "labels|claims")
    brand_q, bc = {}, {}
    for b, qs in cand.items():
        q = next((q for q in qs if q in lab and matches(b, lab[q].get("labels", {}))), None)
        if q:
            brand_q[b] = q
            bc[q] = claims(lab[q], BRAND_P)
    print("brands with an item:", len(brand_q), "of", len(seed["brands"]), flush=True)

    # labels of everything the facts point to
    refs = {v["q"] for d in list(mc.values()) + list(bc.values()) for p, vs in d.items()
            if p not in ("P176", "P1716") for v in vs if "q" in v}
    names = entities(list(refs), "labels")

    def slim(d: dict) -> dict:
        out = {}
        for p, vs in d.items():
            if p in ("P176", "P1716"):
                continue
            out[p] = []
            for v in vs:
                ls = names.get(v.get("q", ""), {}).get("labels", {})
                e = {"q": v.get("q"), "uk": ls.get("uk", {}).get("value"), "en": ls.get("en", {}).get("value"), "value": v.get("value")}
                out[p].append({k: x for k, x in e.items() if x})
        return out
    out = {"source": "Wikidata (CC0), wbgetentities",
           "brands": {b: {"q": q, **slim(bc[q])} for b, q in sorted(brand_q.items())},
           "models": {f"{m['brand']}|{m['name']}": {"q": m["wikidata"], **slim(mc.get(m["wikidata"], {}))} for m in models}}
    (SEED / "wiki_facts.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True) + "\n")
    print("written", SEED / "wiki_facts.json")


if __name__ == "__main__":
    main()
