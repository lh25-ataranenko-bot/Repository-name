"""«Did not find your car?»: visitors tell us which car is missing, editors see the most requested first
and answer each request with the modification they added."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..config import get_settings
from ..db import get_db
from ..models import Brand, CarModel, CarRequest, Generation, Modification, Notification, User
from ..schemas import CarRequestIn, CarRequestModerationIn
from ..security import optional_user, require_editor
from ..services import mailer
from ..services.cache import Counter
from .popular import client_ip

router = APIRouter(prefix="/api", tags=["car-requests"])
log = logging.getLogger("autowise.requests")
write_limit = Counter("car-request", 3600)
MAX_PER_HOUR = 10


def norm(s: str) -> str:
    return " ".join(s.split()).casefold()


def in_catalog(db: Session, brand: str, model: str) -> dict[str, Any] | None:
    """The directory entry for this brand and model, matched case-insensitively, with how many
    modifications the catalogue has for it, so the visitor can be pointed there."""
    row = db.execute(select(Brand.name, CarModel.name, CarModel.id).join(CarModel.brand)
                     .where(func.lower(Brand.name) == norm(brand), func.lower(CarModel.name) == norm(model))).first()
    if row is None:
        return None
    n = db.scalar(select(func.count(Modification.id)).join(Modification.generation).where(Generation.model_id == row[2])) or 0
    return {"brand": row[0], "model": row[1], "modifications": n}


@router.post("/car-requests", status_code=201)
def create_request(body: CarRequestIn, request: Request, user: User | None = Depends(optional_user),
                   db: Session = Depends(get_db)) -> dict[str, Any]:
    key = str(user.id) if user else client_ip(request)
    if write_limit.hit(key) > MAX_PER_HOUR:
        raise HTTPException(429, "Забагато запитів за годину. Спробуйте пізніше.")
    r = CarRequest(brand=" ".join(body.brand.split()), model=" ".join(body.model.split()), year=body.year,
                   details=body.details.strip(), query=(body.query or "").strip() or None,
                   contact=None if user else (str(body.contact) if body.contact else None),
                   user_id=user.id if user else None)
    db.add(r)
    db.commit()
    return {"id": r.id, "status": r.status, "in_catalog": in_catalog(db, r.brand, r.model)}


def item_out(r: CarRequest) -> dict[str, Any]:
    return {"id": r.id, "brand": r.brand, "model": r.model, "year": r.year, "details": r.details, "query": r.query,
            "email": r.user.email if r.user else r.contact, "status": r.status, "slug": r.slug,
            "created_at": r.created_at.isoformat()}


@router.get("/admin/car-requests")
def queue(status: str = Query("new", pattern="^(new|added|rejected)$"), db: Session = Depends(get_db),
          _: User = Depends(require_editor)) -> dict[str, Any]:
    """Requests grouped by brand and model, the most requested first, plus the requests themselves."""
    rows = db.scalars(select(CarRequest).options(joinedload(CarRequest.user)).where(CarRequest.status == status)
                      .order_by(CarRequest.created_at.desc()).limit(1000)).all()
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for r in rows:
        g = groups.setdefault((norm(r.brand), norm(r.model)), {"brand": r.brand, "model": r.model, "count": 0, "years": set(),
                                                               "last_at": r.created_at.isoformat(), "ids": []})
        g["brand"], g["model"] = r.brand, r.model  # rows go newest first: the group keeps the first spelling sent
        g["count"] += 1
        g["ids"].append(r.id)
        if r.year:
            g["years"].add(r.year)
    out = sorted(groups.values(), key=lambda g: (-g["count"], g["brand"].casefold(), g["model"].casefold()))
    for g in out:
        g["years"] = sorted(g["years"])
        g["in_catalog"] = in_catalog(db, g["brand"], g["model"])
    return {"groups": out, "items": [item_out(r) for r in rows]}


def tell_requester(db: Session, r: CarRequest, m: Modification) -> None:
    """Lets the visitor know their car is in the catalogue now: a notice in the cabinet, or a letter to the
    address they left. The caller commits."""
    text = f"Додали авто, яке ви шукали: {m.brand_name} {m.model_name} {m.name}"
    link = f"{get_settings().app_url}/cars/{m.slug}"
    if r.user is not None:
        db.add(Notification(user_id=r.user.id, modification_id=m.id, kind="request", text=text))
    address = r.user.email if r.user is not None and r.user.email_verified and r.user.email_notifications else r.contact
    if address:
        try:
            mailer.send(address, f"AutoWise: {text}", f"{text}\n\nСторінка авто: {link}\n\nДякуємо, що підказали!")
        except Exception:  # a mail failure must not break the editor's action
            log.warning("Не вдалося надіслати лист %s", address, exc_info=True)


@router.patch("/admin/car-requests/{rid}")
def moderate(rid: int, body: CarRequestModerationIn, db: Session = Depends(get_db),
             _: User = Depends(require_editor)) -> dict[str, Any]:
    r = db.get(CarRequest, rid)
    if r is None:
        raise HTTPException(404, "Запит не знайдено")
    m = None
    if body.status == "added":
        if not body.slug:
            raise HTTPException(422, "Вкажіть модифікацію, яку додали: її посилання отримає автор запиту")
        m = db.scalar(select(Modification).where(Modification.slug == body.slug))
        if m is None:
            raise HTTPException(422, "Модифікацію з таким посиланням не знайдено")
    targets = [r]
    if body.all_similar:
        targets = [x for x in db.scalars(select(CarRequest).options(joinedload(CarRequest.user))
                                         .where(CarRequest.status == r.status))
                   if (norm(x.brand), norm(x.model)) == (norm(r.brand), norm(r.model))] or [r]
    for x in targets:
        was_added = x.status == "added"
        x.status, x.slug = body.status, (m.slug if m else None)
        if m is not None and not was_added:
            tell_requester(db, x, m)
    db.commit()
    return {"updated": len(targets), "status": body.status}
