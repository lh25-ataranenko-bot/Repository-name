"""The demo catalogue must pass the same checks as an editor's input in the admin panel."""

import json

from app.schemas import CarCreate, IssueIn
from app.seed.seed import DATA
from app.years import MIN_YEAR, max_year

CARS = json.loads(DATA.read_text(encoding="utf-8"))


def test_every_row_passes_admin_validation():
    for row in CARS:
        fields = {k: v for k, v in row.items() if k not in ("slug", "issues", "status", "updated_at")}
        CarCreate(**fields)
        for i in row["issues"]:
            IssueIn(**i)


def test_unique_slugs_and_names():
    assert len({c["slug"] for c in CARS}) == len(CARS)
    assert len({(c["brand"], c["model"], c["generation"], c["name"]) for c in CARS}) == len(CARS)


def test_consistent_values():
    for c in CARS:
        # year_to empty = still in production
        assert MIN_YEAR <= c["year_from"] <= c["year_ref"] <= (c["year_to"] or max_year()), c["slug"]
        assert (c["ncap"] is None) == (c["ncap_year"] is None), c["slug"]
        if c["fuel"] == "electric":
            assert c["battery"] and c["tank"] is None and c["trans_type"] == "reducer", c["slug"]
        else:
            assert (c["tank"] is None or c["tank"] > 0) and (c["cons_real"] or 0) <= 25 and (c["cons_pass"] or 0) <= 25, c["slug"]


def test_directory_is_consistent():
    from app.schemas import Body
    from typing import get_args
    data = json.loads(DATA.with_name("models.json").read_text(encoding="utf-8"))
    names = [b["name"] for b in data["brands"]]
    assert len(names) == len(set(names))
    keys = [(m["brand"], m["name"]) for m in data["models"]]
    assert len(keys) == len(set(keys))
    for m in data["models"]:
        assert m["brand"] in names and m["body"] in get_args(Body), m
        assert m["year_to"] is None or (m["year_from"] <= m["year_to"] and m["year_to"] >= MIN_YEAR), m  # produced since 1990
        assert m["wikidata"] is None or m["wikidata"].startswith("Q"), m
    # every catalogue model is in the directory under the same name
    assert {(c["brand"], c["model"]) for c in CARS} <= set(keys)


def test_refresh_only_untouched_basic_demo_rows():
    from types import SimpleNamespace
    from app.seed.seed import refresh_demo_row

    def mod(**kw):
        return SimpleNamespace(id=kw.pop("id", 1), status="unverified", source="Довідник AutoWise: основні характеристики (не перевірено)",
                               reliability=None, issues=[], updated_at=None, **kw)
    newer = {"slug": "x", "brand": "B", "model": "M", "generation": "G", "reliability": 70, "status": "partial",
             "source": "Каталог виробника, Euro NCAP (демо)", "updated_at": "2026-11-06", "issues": []}
    m = mod()
    assert refresh_demo_row(m, newer, edited=set()) and m.reliability == 70 and m.status == "partial"
    assert not refresh_demo_row(mod(id=7), newer, edited={7})  # an editor changed it
    assert not refresh_demo_row(SimpleNamespace(id=2, status="verified", source="Довідник AutoWise"), newer, set())
    assert not refresh_demo_row(mod(), {**newer, "source": "Довідник AutoWise: основні"}, set())  # nothing newer


def test_prune_removes_only_untouched_unreferenced_demo_rows():
    """Dropped demo rows go; anything a user saved or an editor touched stays (the FKs cascade, so a blind
    delete would take favourites and reviews with it)."""
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Favorite, Modification, User
    from app.seed.seed import prune_demo_rows

    with SessionLocal() as db:
        free, liked, edited = db.scalars(select(Modification).limit(3)).all()
        for m in (free, liked, edited):  # make them look like untouched demo rows (rolled back at the end)
            m.status, m.source = "unverified", "Довідник AutoWise: основні характеристики (не перевірено)"
        free.status, free.source = "partial", "Каталог виробника, Euro NCAP (демо)"  # a described demo row goes too
        admin = db.scalar(select(User))
        db.add(Favorite(user_id=admin.id, modification_id=liked.id))
        db.flush()
        keep = {m.slug for m in db.scalars(select(Modification))} - {free.slug, liked.slug, edited.slug}
        assert prune_demo_rows(db, keep, {edited.id}) == 1
        assert db.get(Modification, free.id) is None
        assert db.get(Modification, liked.id) is not None and db.get(Modification, edited.id) is not None
        db.rollback()


def test_renamed_generation_is_followed_unless_edited():
    """A generation renamed in the demo data moves untouched entries over and leaves no empty generation behind;
    an entry an editor changed stays where it is."""
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Generation, Modification
    from app.seed.seed import move_to_generation, prune_empty_generations

    with SessionLocal() as db:
        mod = db.scalar(select(Modification).where(Modification.slug == "bmw-f30-320i"))
        old = mod.generation
        row = {"brand": "BMW", "model": "3 Series", "generation": "F30 (тест)"}
        assert not move_to_generation(db, mod, row, {mod.id})  # edited: stays
        assert move_to_generation(db, mod, row, set())
        assert mod.generation.name == "F30 (тест)" and mod.generation.model_id == old.model_id
        for m in list(old.modifications):  # empty the old generation completely
            m.generation = mod.generation
        db.flush()
        assert prune_empty_generations(db) >= 1
        assert db.scalar(select(Generation).where(Generation.id == old.id)) is None
        db.rollback()


def test_renamed_modification_is_followed():
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Modification
    from app.seed.seed import move_to_generation

    with SessionLocal() as db:
        mod = db.scalar(select(Modification).where(Modification.slug == "bmw-f30-320i"))
        row = {"brand": "BMW", "model": "3 Series", "generation": mod.generation.name, "name": "320i (тест)"}
        assert move_to_generation(db, mod, row, set()) and mod.name == "320i (тест)"
        assert not move_to_generation(db, mod, row, set())  # already in place
        db.rollback()


def test_renamed_model_keeps_old_name_as_alias():
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Brand, CarModel
    from app.seed.seed import get_or_create, merge_alias, rename_models

    assert merge_alias("EZ-6/Mazda6e", "Mazda6e/Mazda 6e") == "EZ-6/Mazda6e/Mazda 6e"
    assert merge_alias(None, "") is None
    with SessionLocal() as db:
        brand = get_or_create(db, Brand, name="Mazda")
        for m in db.scalars(select(CarModel).where(CarModel.brand_id == brand.id, CarModel.name == "6e")):
            m.name = "6e (тест)"
        db.add(CarModel(brand_id=brand.id, name="Mazda6e", alias="EZ-6"))
        db.flush()
        assert rename_models(db) >= 1
        m = db.scalar(select(CarModel).where(CarModel.brand_id == brand.id, CarModel.name == "6e"))
        assert m is not None and m.alias == "EZ-6/Mazda6e"
        db.rollback()


def test_entry_follows_merge_into_another_model():
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import CarModel, Modification
    from app.seed.seed import move_to_generation

    with SessionLocal() as db:
        mod = db.scalar(select(Modification).where(Modification.slug == "bmw-f30-320i"))
        other = db.scalar(select(CarModel).where(CarModel.brand_id == mod.generation.model.brand_id,
                                                 CarModel.id != mod.generation.model_id))
        row = {"brand": "BMW", "model": other.name, "generation": "F30 (тест)"}
        assert move_to_generation(db, mod, row, set())
        assert mod.generation.model_id == other.id and mod.generation.name == "F30 (тест)"
        assert not move_to_generation(db, mod, {**row, "model": "Немає такої"}, set())
        db.rollback()


def test_new_fields_fill_only_empty_unedited_entries():
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Modification
    from app.seed.seed import fill_new_fields

    with SessionLocal() as db:
        mod = db.scalar(select(Modification).where(Modification.slug == "bmw-f30-320i"))
        mod.weight, mod.engine_code, mod.source = None, "B48 (редактор)", "Каталог виробника"
        row = {"weight": 1450, "engine_code": "N20"}
        assert not fill_new_fields(mod, row, {mod.id})  # edited: untouched
        assert fill_new_fields(mod, row, set())
        assert mod.weight == 1450 and mod.engine_code == "B48 (редактор)"  # a set code is never replaced
        db.rollback()


def test_catalogue_weights_and_engine_codes_are_plausible():
    import json
    from pathlib import Path
    rows = json.loads((Path(__file__).parents[1] / "app/seed/cars.json").read_text(encoding="utf-8"))
    weights = [r["weight"] for r in rows if r.get("weight")]
    assert len(weights) > len(rows) / 2 and all(400 <= w <= 6000 for w in weights)
    assert sum(1 for r in rows if r.get("engine_code")) > len(rows) / 5


def test_untouched_demo_entry_follows_new_faults():
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Modification
    from app.seed.seed import fill_new_fields

    with SessionLocal() as db:
        mod = db.scalar(select(Modification).where(Modification.slug == "bmw-f30-320i"))
        mod.status, mod.source = "partial", "Характеристики: тест (демо)"
        row = {"reliability": 61, "reliability_confidence": "середня",
               "issues": [{"part": "Ланцюг ГРМ (N20)", "frequency": "іноді", "cost": 1800}]}
        assert not fill_new_fields(mod, row, {mod.id})  # edited: untouched
        assert fill_new_fields(mod, row, set())
        assert mod.reliability == 61 and [i.part for i in mod.issues] == ["Ланцюг ГРМ (N20)"]
        assert not fill_new_fields(mod, row, set())  # already in step
        db.rollback()


def test_every_entry_has_engine_or_gearbox_faults():
    import json
    from pathlib import Path
    rows = json.loads((Path(__file__).parents[1] / "app/seed/cars.json").read_text(encoding="utf-8"))
    assert all(r["issues"] for r in rows)


def test_ncap_ratings_are_plausible():
    # a rating belongs to the generation (its first versions included), but cannot come years after it ended
    last = {}
    for c in CARS:
        key = (c["brand"], c["model"], c["generation"])
        last[key] = max(last.get(key, 0), c["year_to"] or max_year())
    for c in CARS:
        if c["ncap_year"] is not None:
            assert 0 <= c["ncap"] <= 5, c["slug"]
            assert 1997 <= c["ncap_year"] <= last[(c["brand"], c["model"], c["generation"])] + 1, c["slug"]


def test_ncap_import_prefers_the_rating_in_force_for_each_version(tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parents[1] / "scripts/catalog"))
    import ncap_import

    row = dict(brand="Volkswagen", model="T-Cross", generation="C1", ncap=None, ncap_year=None, status="partial")
    cars = [dict(row, slug="old", year_from=2019, year_to=2023), dict(row, slug="new", year_from=2024, year_to=None),
            dict(row, slug="kept", year_from=2019, year_to=2023, status="verified", ncap=4, ncap_year=2019)]
    (tmp_path / "cars.json").write_text(json.dumps(cars))
    url = "https://www.euroncap.com/assessments/volkswagen/t-cross/"
    (tmp_path / "ncap.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"url": url + "0700/", "title": "VW T-Cross", "year": "2019", "stars": "5"},
        {"url": url + "1200/", "title": "VW T-Cross", "year": "2025", "stars": "3"},
        {"url": url + "1200sp/", "title": "VW T-Cross", "year": "2025", "stars": "4"},  # optional safety pack
    ]))
    sys.argv = ["ncap_import.py", str(tmp_path / "cars.json"), str(tmp_path / "ncap.jsonl"), "--write"]
    ncap_import.main()
    out = {c["slug"]: (c["ncap"], c["ncap_year"]) for c in json.loads((tmp_path / "cars.json").read_text())}
    assert out == {"old": (5, 2019), "new": (3, 2025), "kept": (4, 2019)}


def test_nhtsa_models_match_catalogue_names_and_generations():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parents[1] / "scripts/catalog"))
    import nhtsa_import as n

    assert n.model_matches("Toyota", "RAV4", "RAV4 HYBRID") and n.model_matches("Honda", "CR-V", "CR-V")
    assert not n.model_matches("Toyota", "RAV4", "RAV4 EV PROTOTYPE") and not n.model_matches("Kia", "Rio", "RIO5X")
    assert n.model_matches("BMW", "3 Series", "330I") and not n.model_matches("BMW", "3 Series", "M340")
    assert n.model_matches("Mercedes-Benz", "C-Class", "C300") and n.model_matches("Lexus", "RX", "RX 350")
    row = dict(brand="Toyota", model="RAV4")
    gens = n.generations([dict(row, generation="XA40", year_from=2012, year_to=2018),
                          dict(row, generation="XA50", year_from=2018, year_to=None)])[("Toyota", "RAV4")]
    assert n.gen_for_year(gens, 2015) == "XA40" and n.gen_for_year(gens, 2021) == "XA50"
    assert n.gen_for_year(gens, 2018) is None  # the changeover year is ambiguous: skipped


def test_fault_names_have_balanced_brackets():
    from collections import Counter
    cars = json.loads(DATA.read_text(encoding="utf-8"))
    bad = Counter(i["part"] for c in cars for i in c["issues"] if i["part"].count("(") != i["part"].count(")")
                  or i["part"].endswith("))") and "((" in i["part"])
    assert not bad, bad.most_common(5)
