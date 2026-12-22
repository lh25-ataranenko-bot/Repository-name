"""Facts for the brand and model hints, from Wikidata (CC0): app/seed/wiki_facts.json.

    python3 scripts/wiki_facts.py

Models: the Wikidata item each catalogue model was checked against (models.json "wikidata"): predecessor,
successor, designer, assembly plants, vehicle class. Brands: the company most of a brand's models name as
manufacturer, else an automobile-maker item whose English label is the brand's name: founding year, founders,
parent company, headquarters, dissolution. A handful of queries, paced, with a descriptive User-Agent.
"""

import collections
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SEED = Path(__file__).resolve().parent.parent / "app" / "seed"
UA = {"User-Agent": "AutoWise-catalogue-build/1.0 (car comparison catalogue; one-off fact import)",
      "Accept": "application/sparql-results+json"}


def sparql(q: str) -> list[dict]:
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                out = json.load(r)["results"]["bindings"]
            time.sleep(3)
            return out
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == 3:
                raise
            wait = int(e.headers.get("retry-after") or 30) + 2
            print(f"  Wikidata asked to wait {wait} s", flush=True)
            time.sleep(wait)
    return []


def val(b: dict, k: str) -> str | None:
    return b[k]["value"] if k in b else None


def qid(uri: str | None) -> str | None:
    return uri.rsplit("/", 1)[-1] if uri else None


LABEL = """OPTIONAL { ?v rdfs:label ?vu FILTER(LANG(?vu) = "uk") } OPTIONAL { ?v rdfs:label ?ve FILTER(LANG(?ve) = "en") }"""


def props(items: list[str], plist: list[str]) -> dict[str, dict[str, list]]:
    out: dict[str, dict[str, list]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for i in range(0, len(items), 100):
        print("  items", i, "/", len(items), flush=True)
        chunk = " ".join("wd:" + q for q in items[i:i + 100])
        ps = " ".join("wdt:" + p for p in plist)
        rows = sparql(f"""SELECT ?item ?p ?v ?vu ?ve WHERE {{ VALUES ?item {{ {chunk} }} VALUES ?p {{ {ps} }}
                          ?item ?p ?v . {LABEL} }}""")
        for b in rows:
            p = qid(val(b, "p"))
            v = val(b, "v")
            entry = {"q": qid(v) if v and v.startswith("http://www.wikidata.org/entity/") else None,
                     "uk": val(b, "vu"), "en": val(b, "ve"), "value": None if (v or "").startswith("http") else v}
            if entry not in out[qid(val(b, "item"))][p]:
                out[qid(val(b, "item"))][p].append(entry)
    return out


def main() -> None:
    seed = json.loads((SEED / "models.json").read_text())
    models = [m for m in seed["models"] if m.get("wikidata")]
    mq = sorted({m["wikidata"] for m in models})
    mp = props(mq, ["P1365", "P1366", "P287", "P1071", "P279", "P31", "P176"])
    print("models with facts:", len(mp))

    # brand → manufacturer most of its models name
    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for m in models:
        for e in mp.get(m["wikidata"], {}).get("P176", []):
            if e["q"]:
                votes[m["brand"]][e["q"]] += 1
    brand_q = {b: c.most_common(1)[0][0] for b, c in votes.items()}
    missing = [b["name"] for b in seed["brands"] if b["name"] not in brand_q]
    for i in range(0, len(missing), 40):
        labels = " ".join(json.dumps(n) + "@en" for n in missing[i:i + 40])
        rows = sparql(f"""SELECT ?l ?item WHERE {{ VALUES ?l {{ {labels} }} ?item rdfs:label ?l .
                          ?item wdt:P31 ?t . VALUES ?t {{ wd:Q786820 wd:Q431289 wd:Q4830453 wd:Q891723 wd:Q6881511 }} }}""")
        for b in rows:
            brand_q.setdefault(val(b, "l"), qid(val(b, "item")))
    bp = props(sorted(set(brand_q.values())), ["P571", "P112", "P749", "P127", "P159", "P576"])
    print("brands with an item:", len(brand_q), "of", len(seed["brands"]))

    def slim(d: dict) -> dict:
        return {p: [{k: v for k, v in e.items() if v} for e in vs] for p, vs in d.items()}
    out = {"source": "Wikidata (CC0), query.wikidata.org",
           "brands": {b: {"q": q, **slim(bp.get(q, {}))} for b, q in sorted(brand_q.items())},
           "models": {f"{m['brand']}|{m['name']}": {"q": m["wikidata"], **slim(mp.get(m["wikidata"], {}))} for m in models}}
    (SEED / "wiki_facts.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
