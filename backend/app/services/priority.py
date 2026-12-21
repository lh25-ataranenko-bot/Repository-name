"""Which catalogue entries an editor should verify first: the models most common on the Ukrainian market and the
pages people actually open."""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import CarViewDay, Favorite, Modification

# The most common models on the Ukrainian new and used car market (registrations and listings, 2020s).
TOP_MODELS = {
    "Volkswagen": ("Passat", "Golf", "Jetta", "Tiguan", "Touran", "Caddy", "Polo", "Touareg", "Transporter"),
    "Skoda": ("Octavia", "Superb", "Fabia", "Kodiaq", "Rapid", "Karoq"),
    "Toyota": ("Camry", "RAV4", "Corolla", "Land Cruiser Prado", "Land Cruiser", "Auris"),
    "Renault": ("Megane", "Logan", "Duster", "Kangoo", "Sandero", "Trafic", "Captur", "Arkana", "Koleos", "Fluence"),
    "Ford": ("Focus", "Fusion", "Mondeo", "Escape", "Kuga", "Transit"),
    "BMW": ("3 Series", "5 Series", "X5", "X3", "X1"),
    "Mercedes-Benz": ("E-Class", "C-Class", "Sprinter", "GLE", "Vito", "S-Class"),
    "Audi": ("A4", "A6", "Q5", "Q7", "A3"),
    "Hyundai": ("Tucson", "Santa Fe", "Elantra", "Sonata", "Accent", "i30"),
    "Kia": ("Sportage", "Ceed", "Sorento", "Rio", "K5", "Niro"),
    "Nissan": ("Qashqai", "Leaf", "X-Trail", "Rogue", "Juke", "Note"),
    "Mitsubishi": ("Outlander", "Lancer", "Pajero"),
    "Mazda": ("6", "CX-5", "3"),
    "Honda": ("CR-V", "Accord", "Civic"),
    "Chevrolet": ("Lacetti", "Aveo", "Cruze", "Malibu"),
    "Opel": ("Astra", "Vectra", "Zafira", "Insignia", "Vivaro", "Combo"),
    "Peugeot": ("308", "3008", "508", "Partner"),
    "Citroen": ("C4", "Berlingo"),
    "Tesla": ("Model 3", "Model Y", "Model S"),
    "Subaru": ("Forester", "Outback"),
    "Lexus": ("RX",),
    "Volvo": ("XC60", "XC90"),
    "Fiat": ("Doblo",),
    "Daewoo": ("Lanos", "Matiz"),
    "ZAZ": ("Lanos", "Sens"),
}
TOP = {(b, m) for b, ms in TOP_MODELS.items() for m in ms}

# What an editor confirms against the manufacturer's data (brochure, configurator, homologation) before verifying.
CHECKLIST = [
    ("years", "Роки випуску"), ("displacement", "Об’єм, см³"), ("hp", "Потужність, к.с."), ("torque", "Момент, Н·м"),
    ("transmission", "КПП"), ("drive", "Привід"), ("engine_code", "Код двигуна"), ("acc", "0–100 км/год, с"),
    ("vmax", "Макс. швидкість"), ("cons_pass", "Витрата (паспорт)"), ("weight", "Споряджена маса, кг"),
    ("dims", "Д × Ш × В, мм"), ("trunk", "Багажник, л"), ("ncap", "Euro NCAP (euroncap.com)"),
]


def check_value(c: dict, key: str):
    if key == "years":
        return f"{c['year_from']}–{c['year_to'] or 'н.ч.'}"
    if key == "dims":
        return f"{c['length']} × {c['width']} × {c['height']}" if c.get("length") else None
    if key == "ncap":
        return f"{c['ncap']}★ ({c['ncap_year']})" if c.get("ncap") is not None else None
    if key in c.get("estimated", []):
        return f"≈ {c[key]} (оцінка, джерела немає)"
    return c.get(key)


def queue(db: Session, cars: list[dict], limit: int = 50) -> dict:
    since = date.today() - timedelta(days=90)
    ids = dict(db.execute(select(Modification.slug, Modification.id)).all())
    views = dict(db.execute(select(CarViewDay.modification_id, func.sum(CarViewDay.views))
                            .where(CarViewDay.day >= since).group_by(CarViewDay.modification_id)).all())
    favs = dict(db.execute(select(Favorite.modification_id, func.count()).group_by(Favorite.modification_id)).all())

    def score(c: dict) -> float:
        i = ids.get(c["slug"])
        return (1000 if (c["brand"], c["model"]) in TOP else 0) + (views.get(i) or 0) + 5 * (favs.get(i) or 0) \
            + (c["year_from"] or 0) / 100  # newer first among equals

    top_cars = [c for c in cars if (c["brand"], c["model"]) in TOP]
    todo = sorted((c for c in cars if c["status"] != "verified"), key=score, reverse=True)[:limit]
    return {
        "top_total": len(top_cars), "top_verified": sum(c["status"] == "verified" for c in top_cars),
        "verified": sum(c["status"] == "verified" for c in cars), "total": len(cars),
        "items": [{"slug": c["slug"], "name": f"{c['brand']} {c['model']} {c['name']}", "generation": c["generation"],
                   "status": c["status"], "source": c["source"], "top": (c["brand"], c["model"]) in TOP,
                   "views": views.get(ids.get(c["slug"])) or 0,
                   "checklist": [{"key": k, "label": label, "value": check_value(c, k)} for k, label in CHECKLIST]}
                  for c in todo],
    }


# Per-row checks that point the editor at the values most likely to need a correction.
def row_flags(c: dict, siblings: list[dict]) -> list[str]:
    flags = []
    if c.get("fuel") != "electric" and not c.get("engine_code"):
        flags.append("код двигуна невідомий")
    if "weight" in c.get("estimated", []):
        flags.append("маса — оцінка")
    elif not c.get("weight"):
        flags.append("немає маси")
    for key, label in (("hp", "потужності"), ("torque", "моменту"), ("acc", "розгону"), ("cons_pass", "витрати")):
        if c.get(key) is None:
            flags.append(f"немає {label}")
    if c.get("ncap_reference"):
        flags.append("NCAP довідково")
    twin = [s for s in siblings if s is not c and all(s.get(k) == c.get(k) for k in
                                                      ("fuel", "displacement", "hp", "trans_type", "drive", "year_from"))]
    if twin:
        flags.append("схожа на " + twin[0]["name"] + " — можливий дублікат")
    return flags


def generations(db: Session, cars: list[dict], limit: int = 30) -> dict:
    """The verify queue by generation: an editor checks all versions of a popular generation in one go, against the
    manufacturer's data and Euro NCAP, with the values that most likely need a correction flagged."""
    since = date.today() - timedelta(days=90)
    ids = dict(db.execute(select(Modification.slug, Modification.id)).all())
    views = dict(db.execute(select(CarViewDay.modification_id, func.sum(CarViewDay.views))
                            .where(CarViewDay.day >= since).group_by(CarViewDay.modification_id)).all())
    groups: dict[tuple, list[dict]] = {}
    for c in cars:
        groups.setdefault((c["brand"], c["model"], c["generation"]), []).append(c)

    def popular(key, rows):
        return key[:2] in TOP and max((r["year_to"] or 9999) for r in rows) >= 2000

    pop = {k: rows for k, rows in groups.items() if popular(k, rows)}
    seen = {k: sum(views.get(ids.get(r["slug"])) or 0 for r in rows) for k, rows in groups.items()}
    todo = [k for k, rows in groups.items() if any(r["status"] != "verified" for r in rows) and (k in pop or seen[k])]
    todo.sort(key=lambda k: (k in pop, seen[k], max(r["year_from"] or 0 for r in groups[k])), reverse=True)
    items = []
    for k in todo[:limit]:
        rows = sorted(groups[k], key=lambda r: (r["year_from"] or 0, r["fuel"], r["displacement"] or 0, r["hp"] or 0))
        ncap = {(r["ncap"], r["ncap_year"], r.get("ncap_source")) for r in rows if r.get("ncap") is not None}
        items.append({
            "brand": k[0], "model": k[1], "generation": k[2], "top": k in pop, "views": seen[k],
            "years": f"{min(r['year_from'] for r in rows)}–{max(r['year_to'] or 0 for r in rows) or 'н.ч.'}",
            "verified": sum(r["status"] == "verified" for r in rows), "total": len(rows),
            "ncap": [{"stars": s, "year": y, "source": src} for s, y, src in sorted(ncap, key=lambda x: (x[1], x[0]))],
            "sources": sorted({r["source"] for r in rows if r.get("source")}),
            "rows": [{"slug": r["slug"], "name": r["name"], "status": r["status"],
                      "years": f"{r['year_from']}–{r['year_to'] or 'н.ч.'}",
                      "values": {key: check_value(r, key) for key, _ in CHECKLIST if key not in ("ncap", "years")},
                      "flags": row_flags(r, rows)} for r in rows],
        })
    pop_rows = [r for rows in pop.values() for r in rows]
    return {
        "popular_generations": len(pop),
        "popular_generations_verified": sum(all(r["status"] == "verified" for r in rows) for rows in pop.values()),
        "popular_rows": len(pop_rows), "popular_rows_verified": sum(r["status"] == "verified" for r in pop_rows),
        "columns": [{"key": key, "label": label} for key, label in CHECKLIST if key not in ("ncap", "years")],
        "items": items,
    }
