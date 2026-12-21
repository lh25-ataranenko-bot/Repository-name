"""Loads the demo catalogue and creates the first admin.

Usage: python -m app.seed.seed
Idempotent: existing modifications (by slug) are left untouched.
"""

import json
import os
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import SessionLocal
from ..models import (Brand, CarModel, CarPhoto, CarViewDay, ChangeLog, Favorite, GarageCar, Generation, Issue,
                      Modification, Notification, Review, User)
from ..security import hash_password

DATA = Path(__file__).with_name("cars.json")
DIRECTORY = Path(__file__).with_name("models.json")


def get_or_create(db: Session, model, **kw):
    obj = db.scalar(select(model).filter_by(**kw))
    if obj is None:
        obj = model(**kw)
        db.add(obj)
        db.flush()
    return obj


def seed(db: Session, demo_catalogue: bool = True) -> int:
    added = 0
    edited = set(db.scalars(select(ChangeLog.modification_id).where(ChangeLog.modification_id.is_not(None))))
    rename_models(db)
    for row in (json.loads(DATA.read_text(encoding="utf-8")) if demo_catalogue else []):
        existing = db.scalar(select(Modification).where(Modification.slug == row["slug"]))
        if existing is not None:
            refresh_demo_row(existing, row, edited)
            fill_new_fields(existing, row, edited)
            move_to_generation(db, existing, row, edited)
            continue
        row = dict(row)
        issues = row.pop("issues")
        brand = get_or_create(db, Brand, name=row.pop("brand"))
        model = get_or_create(db, CarModel, brand_id=brand.id, name=row.pop("model"))
        gen = get_or_create(db, Generation, model_id=model.id, name=row.pop("generation"))
        row["updated_at"] = date.fromisoformat(row["updated_at"]) if row.get("updated_at") else None
        mod = Modification(generation_id=gen.id, **row)
        mod.issues = [Issue(**i) for i in issues]
        db.add(mod)
        added += 1

    if demo_catalogue:
        prune_demo_rows(db, {row["slug"] for row in json.loads(DATA.read_text(encoding="utf-8"))}, edited)
        prune_empty_generations(db)
        prune_dropped_models(db)
    seed_directory(db)
    s = get_settings()
    if not db.scalar(select(User).where(User.email == s.admin_email)):
        db.add(User(email=s.admin_email, name="Адміністратор", role="admin", email_verified=True,
                    password_hash=hash_password(s.admin_password)))
    db.commit()
    return added


# Demo entries that only had basic specs and were never touched by an editor take the newer demo data
# (reliability, faults, running costs added later). Anything an editor changed is left alone.
REFRESHABLE_SOURCE = "Довідник AutoWise"


def refresh_demo_row(mod: Modification, row: dict, edited: set[int]) -> bool:
    if mod.id in edited or mod.status != "unverified" or not (mod.source or "").startswith(REFRESHABLE_SOURCE):
        return False
    if row.get("source", "").startswith(REFRESHABLE_SOURCE):
        return False  # the demo data has nothing newer for this one
    skip = {"slug", "brand", "model", "generation", "issues", "updated_at"}
    for k, v in row.items():
        if k not in skip:
            setattr(mod, k, v)
    mod.updated_at = date.fromisoformat(row["updated_at"]) if row.get("updated_at") else mod.updated_at
    mod.issues = [Issue(**i) for i in row["issues"]]
    return True


# Model names corrected in the catalogue: (brand, old name) -> new name. The old name stays in the alias, so
# searching for it still works. A model is renamed only while the new name is free.
MODEL_RENAMES = {
    ("Mazda", "Mazda6e"): "6e",
    ("MG", "MG3"): "3", ("MG", "MG4"): "4", ("MG", "MG5"): "5", ("MG", "MG6"): "6", ("MG", "MG7"): "7", ("MG", "MGF"): "F",
    ("DS", "DS 3"): "3", ("DS", "DS 4"): "4", ("DS", "DS 5"): "5", ("DS", "DS 5LS"): "5LS", ("DS", "DS 7"): "7",
    ("DS", "DS 9"): "9", ("DR", "DR2"): "2", ("DR", "DR5"): "5",
    ("Renault", "4 E-Tech"): "4", ("Volkswagen", "ID.Cross"): "ID. Cross",
    ("GAZ", "Волга"): "Volga", ("GAZ", "Газель"): "Gazelle", ("GAZ", "Соболь"): "Sobol",
    ("Moskvich", "Князь Владимир"): "Knyaz Vladimir", ("Moskvich", "Святогор"): "Svyatogor", ("UAZ", "Буханка"): "452",
    ("ZAZ", "Сенс"): "Sens", ("ZAZ", "Славута"): "Slavuta", ("ZAZ", "Таврія"): "Tavria", ("ZAZ", "Таврія Нова"): "Tavria Nova",
    ("ZAZ", "Таврія Пікап"): "Tavria Pickup", ("ZAZ", "Шанс"): "Chance",
}
# Models that duplicated another one and were merged into it; removed once nothing is left in them.
DROPPED_MODELS = {("Mazda", "Premacy"), ("Mazda", "Xedos 9"), ("Mercedes-Benz", "W124")}


def rename_models(db: Session) -> int:
    renamed = 0
    for (brand_name, old), new in MODEL_RENAMES.items():
        brand = db.scalar(select(Brand).where(Brand.name == brand_name))
        if brand is None:
            continue
        model = db.scalar(select(CarModel).where(CarModel.brand_id == brand.id, CarModel.name == old))
        if model is None or db.scalar(select(CarModel.id).where(CarModel.brand_id == brand.id, CarModel.name == new)):
            continue
        model.name = new
        model.alias = merge_alias(model.alias, old)
        renamed += 1
    db.flush()
    return renamed


def prune_dropped_models(db: Session) -> int:
    removed = 0
    for brand_name, name in DROPPED_MODELS:
        model = db.scalar(select(CarModel).join(CarModel.brand).where(Brand.name == brand_name, CarModel.name == name))
        if model is not None and not db.scalar(select(Generation.id).where(Generation.model_id == model.id).limit(1)):
            db.delete(model)
            removed += 1
    db.flush()
    return removed


def merge_alias(current: str | None, extra: str | None) -> str | None:
    """Adds the names from `extra` that `current` lacks («A/B» + «B/C» -> «A/B/C»)."""
    names = [a for a in (current or "").split("/") if a]
    names += [a for a in (extra or "").split("/") if a and a not in names]
    return "/".join(names) or None


# Fields the demo data gained later; an entry nobody edited gets them where it has none yet.
NEW_FIELDS = ("weight", "engine_code")


# Values the demo data recomputes (engine and gearbox faults, reliability; Euro NCAP stars matched from the official
# results); they follow the demo data while the entry is an untouched demo one.
ESTIMATES = ("reliability", "reliability_confidence", "ncap", "ncap_year")


def fill_new_fields(mod: Modification, row: dict, edited: set[int]) -> bool:
    if mod.id in edited:
        return False
    changed = False
    for k in NEW_FIELDS:
        if getattr(mod, k) is None and row.get(k) is not None:
            setattr(mod, k, row[k])
            changed = True
    if mod.status != "verified" and is_demo_source(mod.source):
        for k in ESTIMATES:
            if k in row and getattr(mod, k) != row[k]:
                setattr(mod, k, row[k])
                changed = True
        new = [(i["part"], i["frequency"], i["cost"]) for i in row.get("issues") or []]
        if new and new != [(i.part, i.frequency, i.cost) for i in mod.issues]:
            mod.issues = [Issue(**i) for i in row["issues"]]
            changed = True
    return changed


def move_to_generation(db: Session, mod: Modification, row: dict, edited: set[int]) -> bool:
    """Follows a generation or modification renamed in the demo data (e.g. «QL» became «IV (QL)»), or moved to
    another model of the same brand (a merged duplicate). Only for entries no editor touched, and only when the
    target generation has no other modification of that name."""
    gen = mod.generation
    name = row.get("name", mod.name)
    if mod.id in edited or gen.model.brand.name != row["brand"]:
        return False
    if gen.model.name == row["model"] and gen.name == row["generation"] and mod.name == name:
        return False
    model = gen.model
    if model.name != row["model"]:
        model = db.scalar(select(CarModel).where(CarModel.brand_id == model.brand_id, CarModel.name == row["model"]))
        if model is None:
            return False
    same = model.id == gen.model_id and gen.name == row["generation"]
    target = gen if same else get_or_create(db, Generation, model_id=model.id, name=row["generation"])
    if db.scalar(select(Modification.id).where(Modification.generation_id == target.id, Modification.name == name,
                                              Modification.id != mod.id)):
        return False
    mod.generation, mod.name = target, name
    db.flush()
    return True


def prune_empty_generations(db: Session) -> int:
    """Removes generations left without modifications after a rename."""
    empty = db.scalars(select(Generation).where(~Generation.modifications.any())).all()
    for g in empty:
        db.delete(g)
    db.flush()
    return len(empty)


def is_demo_source(source: str | None) -> bool:
    return (source or "").startswith(REFRESHABLE_SOURCE) or (source or "").endswith("(демо)")


def prune_demo_rows(db: Session, slugs: set[str], edited: set[int]) -> int:
    """Removes demo entries that were dropped from the catalogue (e.g. near-duplicates), but only those nobody
    touched: not verified, with a demo source (the basic one or a described «… (демо)» one), never edited. One that something else refers to (a
    review, a favourite, a listing) is kept. Returns how many were removed."""
    # Foreign keys to modifications mostly cascade, so a delete would silently take users' data with it:
    # anything referenced by these tables stays.
    users_data = (Favorite, GarageCar, Review, Notification, CarPhoto, CarViewDay)
    removed = 0
    for mod in db.scalars(select(Modification).where(Modification.status.in_(("unverified", "partial")))).all():
        if mod.slug in slugs or mod.id in edited or not is_demo_source(mod.source):
            continue
        if any(db.scalar(select(t.modification_id).where(t.modification_id == mod.id).limit(1)) for t in users_data):
            continue
        db.delete(mod)
        removed += 1
    db.flush()
    return removed


def seed_directory(db: Session) -> int:
    """Brands and models since 1990 without modifications. Fills empty fields only, so an editor's
    corrections survive a later run. Returns how many models were added."""
    data = json.loads(DIRECTORY.read_text(encoding="utf-8"))
    brands = {}
    for b in data["brands"]:
        brand = get_or_create(db, Brand, name=b["name"])
        brand.country = brand.country or b["country"] or None
        brand.alias = brand.alias or b["alias"] or None
        brands[b["name"]] = brand
    existing = {(m.brand_id, m.name): m for m in db.scalars(select(CarModel))}
    added = 0
    for m in data["models"]:
        brand = brands[m["brand"]]
        model = existing.get((brand.id, m["name"]))
        if model is None:
            model = CarModel(brand_id=brand.id, name=m["name"])
            db.add(model)
            added += 1
        if model.year_from is None:  # never filled: take the directory record
            for k in ("alias", "year_from", "year_to", "body", "years_note", "wikidata"):
                setattr(model, k, m[k])
        else:  # names the directory learned later (e.g. a former name) are added, nothing is removed
            model.alias = merge_alias(model.alias, m["alias"])
            if model.wikidata and model.wikidata != m["wikidata"]:
                model.wikidata = m["wikidata"]  # a corrected link (the old one pointed at another car)
    db.flush()
    return added


if __name__ == "__main__":
    # AUTOWISE_SEED_DEMO=0 creates only the administrator (for a catalogue filled by import).
    demo = os.environ.get("AUTOWISE_SEED_DEMO", "1") != "0"
    with SessionLocal() as session:
        print(f"Додано модифікацій: {seed(session, demo)}")
