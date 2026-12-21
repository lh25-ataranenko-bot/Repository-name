"""Downloads the public Euro NCAP results that ncap_import.py matches to the catalogue.

    python3 ncap_fetch.py   # -> ncap.jsonl: one record per assessment page listed in euroncap.com's sitemap

Only the public HTML assessment pages (robots.txt disallows /api/, which is not used), one every 2 s. The rating
facts (tested model, publication year, stars, kerb weight) are read from the data embedded in the page. Resumes where
it stopped.
"""
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "AutoWiseCatalogBot/1.0 (car catalogue data check)"}


def euroncap(out="ncap.jsonl"):
    sitemap = urllib.request.urlopen(urllib.request.Request("https://www.euroncap.com/sitemap.xml", headers=UA),
                                     timeout=60).read().decode()
    urls = sorted(set(re.findall(r"<loc>(https://www\.euroncap\.com/(?:en/)?assessments/[^<]+/)</loc>", sitemap)))
    done = {json.loads(line)["url"] for line in open(out)} if os.path.exists(out) else set()
    with open(out, "a") as f:
        for u in urls:
            if u in done:
                continue
            try:
                req = urllib.request.Request(urllib.parse.quote(u, safe=":/+%"), headers=UA)  # e.g. «ds/n°7»
                s = urllib.request.urlopen(req, timeout=60).read()
                s = s.decode("utf-8", "ignore").replace('\\"', '"')
            except Exception as e:
                print("error", u, e, flush=True)
                time.sleep(5)
                continue

            def g(rx):
                m = re.search(rx, s)
                return m.group(1) if m else None

            # "ratingYear" is the protocol's year; the year the rating was published is the one Euro NCAP shows
            rec = {"url": u, "tested": g(r'"testedModel":"([^"]*)"'),
                   "year": g(r'"publicationYear":"?(\d{4})') or g(r'"ratingYear":(\d{4})'),
                   "stars": g(r'"starRating":(\d)') or g(r'"safetyRatingStars":(\d)'), "kerb": g(r'"kerbWeight":(\d+)'),
                   "title": html.unescape(g(r"<title>Euro NCAP \| ([^<]*)") or "")}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            time.sleep(2)


if __name__ == "__main__":
    euroncap()
