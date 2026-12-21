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
