import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.auth.api.dependencies import require_authenticated_user
from app.modules.rbac.api.dependencies import get_rbac_repo
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.career.api.schemas import CareerJobCreate, CareerJobUpdate
from app.modules.career.infrastructure.persistence.models import CareerJobModel

router = APIRouter(prefix="/career", tags=["career-admin"], route_class=CleanRoute)


async def require_career_admin(
    user=Depends(require_authenticated_user),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    if user.id is None:
        raise HTTPException(403, "Admin access required.")
    is_admin = await rbac_repo.user_has_role(user.id, "admin")
    is_superadmin = await rbac_repo.user_has_role(user.id, "superadmin")
    if not (is_admin or is_superadmin or user.is_superuser):
        raise HTTPException(403, "Admin or superadmin role required.")
    return user


def make_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:250].strip("-")


def serialize(item: CareerJobModel) -> dict:
    return {
        "id": item.id,
        "uuid": str(item.uuid),
        "slug": item.slug,
        "title": item.title,
        "department": item.department,
        "employment_type": item.employment_type,
        "location": item.location,
        "workplace_type": item.workplace_type,
        "salary_range": item.salary_range,
        "summary": item.summary,
        "description": item.description,
        "responsibilities": item.responsibilities,
        "requirements": item.requirements,
        "benefits": item.benefits,
        "application_deadline": item.application_deadline,
        "status": item.status,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


async def get_job(db: AsyncSession, job_uuid: str) -> CareerJobModel:
    try:
        parsed = UUID(job_uuid)
    except ValueError:
        raise HTTPException(404, "Career job not found.")
    item = await db.scalar(select(CareerJobModel).where(
        CareerJobModel.uuid == parsed,
        CareerJobModel.deleted_at.is_(None),
    ))
    if item is None:
        raise HTTPException(404, "Career job not found.")
    return item


@router.get("")
async def list_jobs(
    search: str | None = None,
    status: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_career_admin),
):
    query = select(CareerJobModel).where(CareerJobModel.deleted_at.is_(None))
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(
            CareerJobModel.title.ilike(term),
            CareerJobModel.department.ilike(term),
        ))
    if status:
        query = query.where(CareerJobModel.status == status)

    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.scalars(
        query.order_by(CareerJobModel.created_at.desc()).offset(offset).limit(limit)
    )
    return SuccessEnvelope(statusCode=200, data={
        "items": [serialize(item) for item in result.all()],
        "total": total or 0,
        "offset": offset,
        "limit": limit,
    })


@router.post("")
async def create_job(
    payload: CareerJobCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_career_admin),
):
    data = payload.model_dump()
    slug = make_slug(data.pop("slug") or data["title"])
    if not slug:
        raise HTTPException(422, "A valid title or slug is required.")
    if data["status"] not in {"draft", "published", "closed"}:
        raise HTTPException(422, "Invalid job status.")

    if await db.scalar(select(CareerJobModel.id).where(CareerJobModel.slug == slug)):
        raise HTTPException(409, "A job with this slug already exists.")

    item = CareerJobModel(slug=slug, created_by_id=user.id, **data)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=201, data=serialize(item))


@router.get("/{job_uuid}")
async def read_job(
    job_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_career_admin),
):
    return SuccessEnvelope(statusCode=200, data=serialize(await get_job(db, job_uuid)))


@router.patch("/{job_uuid}")
async def update_job(
    job_uuid: str,
    payload: CareerJobUpdate,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_career_admin),
):
    item = await get_job(db, job_uuid)
    changes = payload.model_dump(exclude_unset=True)

    if changes.get("status") is not None and changes["status"] not in {"draft", "published", "closed"}:
        raise HTTPException(422, "Invalid job status.")

    if changes.get("slug") is not None:
        changes["slug"] = make_slug(changes["slug"])
        if not changes["slug"]:
            raise HTTPException(422, "A valid slug is required.")
        exists = await db.scalar(select(CareerJobModel.id).where(
            CareerJobModel.slug == changes["slug"],
            CareerJobModel.id != item.id,
        ))
        if exists:
            raise HTTPException(409, "A job with this slug already exists.")

    for key, value in changes.items():
        setattr(item, key, value)

    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.post("/{job_uuid}/publish")
async def publish_job(
    job_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_career_admin),
):
    item = await get_job(db, job_uuid)
    item.status = "published"
    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.post("/{job_uuid}/close")
async def close_job(
    job_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_career_admin),
):
    item = await get_job(db, job_uuid)
    item.status = "closed"
    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.delete("/{job_uuid}")
async def delete_job(
    job_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_career_admin),
):
    item = await get_job(db, job_uuid)
    item.deleted_at = func.now()
    await db.commit()
    return SuccessEnvelope(statusCode=200, data={"deleted": True, "uuid": job_uuid})