"""Euro NCAP star ratings from the official results, matched to catalogue generations.

    python3 ncap_import.py cars.json ncap.jsonl            # report only
    python3 ncap_import.py cars.json ncap.jsonl --write    # fill ncap / ncap_year
    ... --extra import/ncap_2009_2016.csv                  # also the 2009-2016 ratings (see below)
    ... --sources ../../app/seed/ncap_sources.json         # which rows carry an official rating, and its source

ncap.jsonl comes from import/ncap_fetch.py: one record per euroncap.com assessment page (2017 onwards, the ratings the
site still publishes): {"url", "title", "year" (publication year), "stars"}. Ratings with an optional safety pack
(URL suffix "sp"/"s2") are skipped in favour of the standard car's rating; a re-assessment ("ra") replaces the first
result of the same test.

The site no longer publishes ratings before 2017. import/ncap_2009_2016.csv holds the 2009-2016 ratings (overall
stars) from two public datasets that were collected from euroncap.com while those pages were online (GitHub
enesbkorkmaz/euroncap and jdmichaud/euroncap); only make, model, year and stars are kept. Older ratings (1997-2008,
adult-occupant stars) are in neither, so those years keep their reference values.

A rating is matched to a model by name (the longest catalogue model name the title starts with, plus a few European
names the catalogue spells differently) and to the generation on sale in the rating year (the latest generation with a
version made in year - 1 .. year + 1). Each version of the generation gets the latest rating published by the year after
its production ended, so a re-test under a stricter protocol does not rewrite the rating of cars built before it; early
versions of a long-running generation that were gone before the first test keep what they had. Two different ratings
from the same year are left out. Rows an editor marked "verified" are never touched.
"""
import collections
import csv
import html
import itertools
import json
import re
import sys
import unicodedata

BRAND_ALIAS = {"vw": "Volkswagen", "mercedes": "Mercedes-Benz", "mercedes benz": "Mercedes-Benz", "citroën": "Citroen",
               "škoda": "Skoda", "seat": "Seat", "mini": "Mini", "ds": "DS", "mg": "MG", "byd": "BYD", "nio": "Nio",
               "ssangyong": "SsangYong", "kgm": "SsangYong", "lynk&co": "Lynk & Co", "lynk co": "Lynk & Co",
               "land-rover": "Land Rover", "alfa-romeo": "Alfa Romeo", "aston-martin": "Aston Martin",
               "great-wall": "Great Wall", "gwm": "Great Wall", "ora": "ORA", "wey": "Wey", "xpeng": "Xpeng",
               "aion": "GAC", "gwm ora": "ORA"}
# Euro NCAP's (European) model names that the catalogue knows under another name
MODEL_ALIAS = {("Mini", "cooper e"): "Hatch", ("Mini", "cooper"): "Hatch", ("Lynk & Co", "1"): "01",
               ("Lynk & Co", "2"): "02", ("Lynk & Co", "8"): "08",
               ("Omoda", "9"): "C9", ("Omoda", "7"): "C7", ("Omoda", "5"): "C5", ("Jaecoo", "7"): "J7",
               ("Jaecoo", "7 phev"): "J7", ("Jaecoo", "5"): "J5", ("Jaecoo", "8"): "J8", ("Zeekr", "1"): "001",
               ("MG", "mgs5 ev"): "S5 EV", ("Ford", "grand c max"): "C-Max", ("Subaru", "e outback"): "Trailseeker",
               ("Kia", "optima"): "K5", ("Nissan", "np300 navara"): "Navara", ("Alfa Romeo", "giuletta"): "Giulietta",
               ("Nissan", "evalia"): "NV200", ("Nissan", "e nv200 evalia"): "NV200",
               ("GAC", "ut"): "Aion UT", ("GAC", "v"): "Aion V", ("Changan", "deepal s07"): "Deepal S7",
               ("Changan", "deepal s05"): "Deepal S05", ("Changan", "nevo q05"): "Qiyuan Q05", ("Geely", "e2"): "EX2",
               ("Volkswagen", "caravelle"): "Transporter", ("MG", "mg4 ev urban"): "4 Urban",
               ("MG", "mgs6 ev"): "S6 EV", ("Denza", "bao 5"): "B5", ("Wey", "05"): "Coffee 01"}
DROP = re.compile(r"\b(new|all new|the|iv|hybrid|plug in|phev|hev|lwb|swb|\d dr|\d door)\b")


def fold(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def squash(s):
    return fold(s).replace(" ", "")


class Catalogue:
    def __init__(self, cars):
        self.cars = cars
        self.brands = {fold(b): b for b in {c["brand"] for c in cars}}
        self.brands.update({fold(k): v for k, v in BRAND_ALIAS.items() if fold(v) in self.brands})
        self.models = collections.defaultdict(set)
        self.gens = collections.defaultdict(lambda: collections.defaultdict(list))
        for c in cars:
            self.models[c["brand"]].add(c["model"])
            self.gens[(c["brand"], c["model"])][c["generation"]].append(c)

    def brand_of(self, text):
        f = fold(text)
        for k in sorted(self.brands, key=len, reverse=True):
            if f == k or f.startswith(k + " "):
                return self.brands[k], f[len(k):].strip()
        return None, None

    def models_of(self, brand, rest):
        """Catalogue models the name starts with, the best match first (longest, then the exact spelling)."""
        alias = MODEL_ALIAS.get((brand, fold(rest)))
        if alias:
            return [alias]
        rest_s, rest_f = squash(DROP.sub(" ", rest)), fold(DROP.sub(" ", rest))
        hits = [m for m in self.models.get(brand, ()) if squash(m) and rest_s.startswith(squash(m))]
        exact = rest.strip().lower()
        return sorted(hits, key=lambda m: (-len(squash(m)), not (rest_f + " ").startswith(fold(m) + " "),
                                           not exact.startswith(m.lower()), len(m), m))

    def model_of(self, brand, rest):
        hits = self.models_of(brand, rest)
        return hits[0] if hits else None

    def generation(self, brand, model, year, ahead=1):
        best = None
        for g, rows in self.gens[(brand, model)].items():
            y0 = min(r["year_from"] or 9999 for r in rows)
            # a generation counts only if one of its versions was on sale in the rating year
            on_sale = any((r["year_from"] or 9999) <= year + ahead and (r.get("year_to") or 2026) >= year - 1 for r in rows)
            if on_sale and (best is None or y0 > best[0]):
                best = (y0, g)
        return best and best[1]


def euroncap(path):
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r.get("stars") is None or not r.get("year") or not r.get("title"):
            continue
        title = re.sub(r"\s+\d{4} Safety Rating.*$", "", html.unescape(r["title"])).strip()
        title = re.sub(r"^GWM (?=ORA |WEY )", "", title, flags=re.I)
        title = re.sub(r"^CHERY OMODA ?5$", "Omoda C5", title, flags=re.I)
        title = re.sub(r"^firefly firefly$", "Nio Firefly", title, flags=re.I)
        title = re.sub(r"^IM (?=IM\d)", "MG ", title)
        slug, test_id = r["url"].split("/assessments/")[1].split("/")[0::2]
        suffix = re.sub(r"^[a-z]?\d+", "", test_id)
        if suffix.startswith("s"):
            continue  # "sp"/"s2": the rating with an optional safety pack; the standard car's rating is used
        # "ra": a re-assessment, which replaces the first result of the same test; "pm"/"p2": a twin model rated on
        # an earlier test of its sister car (Renault Rafale on the Austral), so it may reach the market later
        yield (slug.replace("-", " "), title, int(r["year"]), int(r["stars"]), suffix == "ra", suffix.startswith("p"),
               r["url"])


def datasets(path):
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            yield (r["make"], r["make"] + " " + r["model"], int(r["year"]), int(r["stars"]), False, False,
                   "github.com/" + r["dataset"])


def main():
    cars_p, ncap_p = sys.argv[1:3]
    extra = sys.argv[sys.argv.index("--extra") + 1] if "--extra" in sys.argv else None
    cars = json.load(open(cars_p, encoding="utf-8"))
    cat = Catalogue(cars)
    found = {}   # (brand, model, generation) -> [(year, stars)], oldest first
    unmatched = []
    per = collections.defaultdict(lambda: collections.defaultdict(set))
    records = itertools.chain(euroncap(ncap_p), datasets(extra) if extra else ())
    for brand_txt, title, year, stars, reassessed, twin, source in records:
        brand, rest = cat.brand_of(title)
        if not brand:
            brand, rest = cat.brand_of(brand_txt + " " + title)
        model = gen = None
        for m in (cat.models_of(brand, rest) if brand else []):
            gen = cat.generation(brand, m, year, ahead=3 if twin else 1)
            if gen:
                model = m
                break
        if not gen:
            unmatched.append(f"{title} ({year})")
            continue
        per[(brand, model, gen)][year].add((reassessed, stars, source))
    for key, years in per.items():
        for y in sorted(years):
            top = max(years[y])[0]
            best = sorted((st, src) for ra, st, src in years[y] if ra == top)
            if len({st for st, _ in best}) == 1:  # two different ratings in one year (rare) are left out
                found.setdefault(key, []).append((y, best[0][0], best[0][1]))
    stats = collections.Counter()
    sources = {}  # slug -> the official rating and where it comes from (shown on the site; see app/seed)
    for (brand, model, gen), ratings in found.items():
        stats["generations"] += 1
        for c in cat.gens[(brand, model)][gen]:
            last = c.get("year_to") or 2026
            if last < ratings[0][0] - 1:
                continue  # an early version of a long-running generation, gone before the first test
            # a re-test (often under a stricter protocol) applies to the versions still made after it
            year, stars, source = [r for r in ratings if r[0] <= last + 1][-1]
            sources[c["slug"]] = {"stars": stars, "year": year, "source": source}
            if c.get("status") == "verified":
                stats["verified_kept"] += 1
                continue
            if c.get("ncap") is None:
                stats["filled"] += 1
            elif (c["ncap"], c.get("ncap_year")) != (stars, year):
                stats["corrected_stars" if c["ncap"] != stars else "corrected_year"] += 1
            else:
                stats["same"] += 1
            c["ncap"], c["ncap_year"] = stars, year
            stats["rows"] += 1
    print(dict(stats))
    print(len(unmatched), "ratings of models the catalogue has no generation for:", ", ".join(unmatched))
    print("rows with a rating:", sum(1 for c in cars if c.get("ncap") is not None), "of", len(cars),
          "| from Euro NCAP's results:", stats["rows"] + stats["verified_kept"])
    if "--sources" in sys.argv:
        with open(sys.argv[sys.argv.index("--sources") + 1], "w", encoding="utf-8") as f:
            # one line per entry: {"slug": [stars, year, source]}
            f.write("{\n" + ",\n".join(json.dumps(k) + ": " + json.dumps([v["stars"], v["year"], v["source"]])
                                       for k, v in sorted(sources.items())) + "\n}\n")
    if "--write" in sys.argv:
        with open(cars_p, "w", encoding="utf-8") as f:
            json.dump(cars, f, ensure_ascii=False, indent=1)
            f.write("\n")


if __name__ == "__main__":
    main()
