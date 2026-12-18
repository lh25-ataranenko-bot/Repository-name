"""Parse code tables out of the Wikibooks "Vehicle Identification Numbers (VIN codes)" pages."""
from __future__ import annotations

import html
import re


def sections(text: str) -> list[tuple[int, str, str]]:
    """Split wikitext into (level, heading, body) — the body runs until the next heading of any level."""
    out, cur, lvl, buf = [], "", 0, []
    for line in text.split("\n"):
        m = re.match(r"^(={2,6})\s*(.*?)\s*\1\s*$", line)
        if m:
            out.append((lvl, cur, "\n".join(buf)))
            lvl, cur, buf = len(m.group(1)), m.group(2), []
        else:
            buf.append(line)
    out.append((lvl, cur, "\n".join(buf)))
    return out


def strip(s: str) -> str:
    s = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", s)
    s = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", s)
    s = re.sub(r"\{\{[^}]*\}\}", "", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("'''", "").replace("''", "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


CODE = r"[0-9A-Z]{1,4}"


def codes_of(cell: str) -> list[str]:
    cell = strip(cell)
    cell = re.sub(r"\(.*?\)", "", cell).strip()
    parts = re.split(r"\s*(?:,|/|&| or | and )\s*", cell)
    out = []
    for p in parts:
        p = p.strip().strip("'\"")
        m = re.fullmatch(r"([0-9A-Z])\s*[-–]\s*([0-9A-Z])", p)
        if m and len(cell) <= 9:  # ranges like "A-D"
            order = "0123456789ABCDEFGHJKLMNPRSTUVWXYZ"
            a, b = order.find(m.group(1)), order.find(m.group(2))
            if 0 <= a <= b:
                out += list(order[a:b + 1])
                continue
        if re.fullmatch(CODE, p):
            out.append(p)
    return out


def entries(body: str) -> list[tuple[str, str]]:
    """(code, description) pairs from bullet lists and wiki/HTML tables."""
    out: list[tuple[str, str]] = []
    # bullets: *A = text, * A - text, *AJ (Type 5K) = text, *'''A''' = text
    for line in body.split("\n"):
        m = re.match(r"^\*+\s*('''|'')?\s*([0-9A-Z][0-9A-Z,/ &\-–]{0,12}?)\s*('''|'')?\s*(\([^)]*\))?\s*(=|–|-|:)\s*(.+)$", line)
        if m:
            for c in codes_of(m.group(2)):
                out.append((c, strip(m.group(6))))
    # wiki tables
    for tbl in re.findall(r"\{\|(.*?)\n\|\}", body, flags=re.S):
        for row in re.split(r"\n\|-[^\n]*", tbl):
            cells = []
            for line in row.split("\n"):
                if line.startswith("|+") or line.startswith("!") or not line.startswith("|"):
                    continue
                for c in line[1:].split("||"):
                    c = re.sub(r'^\s*(?:rowspan|colspan|style|align|width)="?[^|"]*"?\s*\|', "", c)
                    cells.append(c)
            cells = [c for c in cells if strip(c)]
            if len(cells) >= 2:
                cs = codes_of(cells[0])
                if cs:
                    desc = " ".join(strip(c) for c in cells[1:])
                    out += [(c, desc) for c in cs]
    # html tables
    for row in re.findall(r"<tr>(.*?)</tr>", body, flags=re.S):
        cells = [c for c in re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S) if strip(c)]
        if len(cells) >= 2:
            cs = codes_of(cells[0])
            if cs:
                out += [(c, " ".join(strip(x) for x in cells[1:])) for c in cs]
    return out


def find(text: str, heading: str, nth: int = 0) -> str:
    """Body of the nth section whose heading contains `heading`, including its sub-sections."""
    secs = sections(text)
    hits = [i for i, (_, h, _) in enumerate(secs) if heading.lower() in h.lower()]
    if len(hits) <= nth:
        raise KeyError(heading)
    i = hits[nth]
    lvl = secs[i][0]
    parts = [secs[i][2]]
    for lv, h, b in secs[i + 1:]:
        if lv <= lvl:
            break
        parts.append(b)
    return "\n".join(parts)
