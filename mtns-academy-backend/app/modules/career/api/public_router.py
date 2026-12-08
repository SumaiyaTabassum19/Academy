from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.career.api.schemas import PublicCareerJob, PublicCareerJobList
from app.modules.career.infrastructure.persistence.models import CareerJobModel

router = APIRouter(
    prefix="/public/careers",
    tags=["careers-public"],
    route_class=CleanRoute,
)


def public_item(item: CareerJobModel) -> PublicCareerJob:
    return PublicCareerJob(
        uuid=str(item.uuid),
        slug=item.slug,
        title=item.title,
        department=item.department,
        employment_type=item.employment_type,
        location=item.location,
        workplace_type=item.workplace_type,
        salary_range=item.salary_range,
        summary=item.summary,
        description=item.description,
        responsibilities=item.responsibilities,
        requirements=item.requirements,
        benefits=item.benefits,
        application_deadline=item.application_deadline,
        status=item.status,
        created_at=item.created_at,
    )


@router.get(
    "",
    dependencies=[Depends(rate_limit(limit=120, window_seconds=60, scope="public:careers:list"))],
)
async def list_jobs(
    response: Response,
    search: str | None = Query(default=None, max_length=200),
    department: str | None = Query(default=None, max_length=200),
    employment_type: str | None = Query(default=None, max_length=80),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=12, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    conditions = [
        CareerJobModel.status == "published",
        CareerJobModel.deleted_at.is_(None),
    ]

    if search:
        term = f"%{search.strip()}%"
        conditions.append(or_(
            CareerJobModel.title.ilike(term),
            CareerJobModel.department.ilike(term),
            CareerJobModel.summary.ilike(term),
        ))
    if department:
        conditions.append(CareerJobModel.department.ilike(f"%{department.strip()}%"))
    if employment_type:
        conditions.append(CareerJobModel.employment_type.ilike(f"%{employment_type.strip()}%"))

    total = await db.scalar(
        select(func.count()).select_from(CareerJobModel).where(*conditions)
    )
    result = await db.scalars(
        select(CareerJobModel)
        .where(*conditions)
        .order_by(CareerJobModel.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    response.headers["Cache-Control"] = "public, s-maxage=120, stale-while-revalidate=300"
    return SuccessEnvelope(
        statusCode=200,
        data=PublicCareerJobList(
            items=[public_item(item) for item in result.all()],
            total=total or 0,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/{slug}",
    dependencies=[Depends(rate_limit(limit=240, window_seconds=60, scope="public:careers:detail"))],
)
async def get_job(slug: str, response: Response, db: AsyncSession = Depends(get_db)):
    from fastapi import HTTPException

    item = await db.scalar(
        select(CareerJobModel).where(
            CareerJobModel.slug == slug,
            CareerJobModel.status == "published",
            CareerJobModel.deleted_at.is_(None),
        )
    )
    if item is None:
        raise HTTPException(404, "Published job not found.")

    response.headers["Cache-Control"] = "public, s-maxage=300, stale-while-revalidate=600"
    return SuccessEnvelope(statusCode=200, data=public_item(item))