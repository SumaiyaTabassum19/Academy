import re
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.auth.api.dependencies import require_authenticated_user
from app.modules.rbac.api.dependencies import get_rbac_repo
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.scholarship.infrastructure.persistence.models import ScholarshipModel

router = APIRouter(
    prefix="/scholarships",
    tags=["scholarships-admin"],
    route_class=CleanRoute,
)


class ScholarshipCreate(BaseModel):
    title: str
    slug: str | None = None
    provider: str
    country: str
    summary: str
    description: str | None = None
    funding_type: str
    opportunity_type: str
    degree_levels: list[str] = Field(default_factory=list)
    eligible_nationalities: list[str] = Field(default_factory=list)
    fields_of_study: list[str] = Field(default_factory=list)
    deadline: date | None = None
    start_date: date | None = None
    benefits: list[str] = Field(default_factory=list)
    eligibility: list[str] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    application_steps: list[str] = Field(default_factory=list)
    faqs: list[dict[str, str]] = Field(default_factory=list)
    application_url: str | None = None
    official_url: str | None = None
    is_featured: bool = False
    is_published: bool = False


class ScholarshipUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    provider: str | None = None
    country: str | None = None
    summary: str | None = None
    description: str | None = None
    funding_type: str | None = None
    opportunity_type: str | None = None
    degree_levels: list[str] | None = None
    eligible_nationalities: list[str] | None = None
    fields_of_study: list[str] | None = None
    deadline: date | None = None
    start_date: date | None = None
    benefits: list[str] | None = None
    eligibility: list[str] | None = None
    required_documents: list[str] | None = None
    application_steps: list[str] | None = None
    faqs: list[dict[str, str]] | None = None
    application_url: str | None = None
    official_url: str | None = None
    is_featured: bool | None = None
    is_published: bool | None = None


async def require_scholarship_admin(
    user=Depends(require_authenticated_user),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    if user.id is None:
        raise HTTPException(status_code=403, detail="Admin access required.")

    is_admin = await rbac_repo.user_has_role(user.id, "admin")
    is_superadmin = await rbac_repo.user_has_role(user.id, "superadmin")
    if not (is_admin or is_superadmin):
        raise HTTPException(status_code=403, detail="Admin or superadmin role required.")
    return user


def make_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:250].strip("-")


def serialize(item: ScholarshipModel) -> dict:
    return {
        "id": item.id,
        "uuid": str(item.uuid),
        "slug": item.slug,
        "title": item.title,
        "provider": item.provider,
        "country": item.country,
        "summary": item.summary,
        "description": item.description,
        "funding_type": item.funding_type,
        "opportunity_type": item.opportunity_type,
        "degree_levels": item.degree_levels or [],
        "eligible_nationalities": item.eligible_nationalities or [],
        "fields_of_study": item.fields_of_study or [],
        "deadline": item.deadline,
        "start_date": item.start_date,
        "benefits": item.benefits or [],
        "eligibility": item.eligibility or [],
        "required_documents": item.required_documents or [],
        "application_steps": item.application_steps or [],
        "faqs": item.faqs or [],
        "application_url": item.application_url,
        "official_url": item.official_url,
        "is_featured": item.is_featured,
        "is_published": item.is_published,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


async def get_item(db: AsyncSession, scholarship_uuid: str) -> ScholarshipModel:
    try:
        parsed_uuid = UUID(scholarship_uuid)
    except ValueError:
        raise HTTPException(status_code=404, detail="Scholarship not found.")

    item = await db.scalar(
        select(ScholarshipModel).where(
            ScholarshipModel.uuid == parsed_uuid,
            ScholarshipModel.deleted_at.is_(None),
        )
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Scholarship not found.")
    return item


@router.get("")
async def list_scholarships(
    search: str | None = None,
    published: bool | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    query = select(ScholarshipModel).where(ScholarshipModel.deleted_at.is_(None))
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(
            ScholarshipModel.title.ilike(term),
            ScholarshipModel.provider.ilike(term),
            ScholarshipModel.country.ilike(term),
        ))
    if published is not None:
        query = query.where(ScholarshipModel.is_published == published)

    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.scalars(
        query.order_by(ScholarshipModel.created_at.desc()).offset(offset).limit(limit)
    )
    return SuccessEnvelope(
        statusCode=200,
        data={
            "items": [serialize(item) for item in result.all()],
            "total": total or 0,
            "offset": offset,
            "limit": limit,
        },
    )


@router.post("")
async def create_scholarship(
    payload: ScholarshipCreate,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    data = payload.model_dump()
    slug = make_slug(data.pop("slug") or data["title"])
    if not slug:
        raise HTTPException(status_code=422, detail="A valid title or slug is required.")

    exists = await db.scalar(select(ScholarshipModel.id).where(ScholarshipModel.slug == slug))
    if exists:
        raise HTTPException(status_code=409, detail="A scholarship with this slug already exists.")

    item = ScholarshipModel(slug=slug, **data)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=201, data=serialize(item))


@router.get("/{scholarship_uuid}")
async def get_scholarship(
    scholarship_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    item = await get_item(db, scholarship_uuid)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.patch("/{scholarship_uuid}")
async def update_scholarship(
    scholarship_uuid: str,
    payload: ScholarshipUpdate,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    item = await get_item(db, scholarship_uuid)
    changes = payload.model_dump(exclude_unset=True)

    if "slug" in changes and changes["slug"] is not None:
        changes["slug"] = make_slug(changes["slug"])
        if not changes["slug"]:
            raise HTTPException(status_code=422, detail="A valid slug is required.")
        exists = await db.scalar(select(ScholarshipModel.id).where(
            ScholarshipModel.slug == changes["slug"],
            ScholarshipModel.id != item.id,
        ))
        if exists:
            raise HTTPException(status_code=409, detail="A scholarship with this slug already exists.")

    for key, value in changes.items():
        setattr(item, key, value)

    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.post("/{scholarship_uuid}/publish")
async def publish_scholarship(
    scholarship_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    item = await get_item(db, scholarship_uuid)
    item.is_published = True
    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.post("/{scholarship_uuid}/unpublish")
async def unpublish_scholarship(
    scholarship_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    item = await get_item(db, scholarship_uuid)
    item.is_published = False
    await db.commit()
    await db.refresh(item)
    return SuccessEnvelope(statusCode=200, data=serialize(item))


@router.delete("/{scholarship_uuid}")
async def delete_scholarship(
    scholarship_uuid: str,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_scholarship_admin),
):
    item = await get_item(db, scholarship_uuid)
    item.deleted_at = func.now()
    await db.commit()
    return SuccessEnvelope(statusCode=200, data={"deleted": True, "uuid": scholarship_uuid})
