from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import CleanRoute, SuccessEnvelope
from app.core.ratelimit import rate_limit
from app.modules.scholarship.api.schemas import (
    PublicScholarshipListResponse,
    PublicScholarshipResponse,
)
from app.modules.scholarship.infrastructure.persistence.models import ScholarshipModel

router = APIRouter(prefix="/public/scholarships", tags=["scholarships-public"], route_class=CleanRoute)

FEED_CACHE = "public, s-maxage=300, stale-while-revalidate=600"
DETAIL_CACHE = "public, s-maxage=600, stale-while-revalidate=1800"


def _public_item(item: ScholarshipModel) -> PublicScholarshipResponse:
    return PublicScholarshipResponse(
        uuid=str(item.uuid),
        slug=item.slug,
        title=item.title,
        provider=item.provider,
        country=item.country,
        summary=item.summary,
        description=item.description,
        funding_type=item.funding_type,
        degree_levels=item.degree_levels or [],
        eligible_nationalities=item.eligible_nationalities or [],
        fields_of_study=item.fields_of_study or [],
        deadline=item.deadline,
        start_date=item.start_date,
        benefits=item.benefits or [],
        eligibility=item.eligibility or [],
        required_documents=item.required_documents or [],
        application_steps=item.application_steps or [],
        faqs=item.faqs or [],
        application_url=item.application_url,
        official_url=item.official_url,
        is_featured=item.is_featured,
    )


@router.get(
    "",
    dependencies=[Depends(rate_limit(limit=120, window_seconds=60, scope="public:scholarships:list"))],
    response_model=SuccessEnvelope[PublicScholarshipListResponse],
    summary="List published scholarships",
)
async def list_scholarships(
    response: Response,
    search: str | None = Query(default=None, max_length=200),
    country: str | None = Query(default=None, max_length=200),
    funding_type: str | None = Query(default=None, max_length=150),
    degree_level: str | None = Query(default=None, max_length=150),
    nationality: str | None = Query(default=None, max_length=150),
    opportunity_type: str | None = Query(default=None, max_length=150),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=12, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    conditions = [
        ScholarshipModel.is_published.is_(True),
        ScholarshipModel.deleted_at.is_(None),
    ]

    if search:
        term = f"%{search.strip()}%"
        conditions.append(or_(
            ScholarshipModel.title.ilike(term),
            ScholarshipModel.provider.ilike(term),
            ScholarshipModel.summary.ilike(term),
        ))
    if country:
        conditions.append(ScholarshipModel.country.ilike(f"%{country.strip()}%"))
    if funding_type:
        conditions.append(ScholarshipModel.funding_type.ilike(f"%{funding_type.strip()}%"))
    if degree_level:
        conditions.append(ScholarshipModel.degree_levels.contains([degree_level]))
    if nationality:
        conditions.append(ScholarshipModel.eligible_nationalities.contains([nationality]))
    if opportunity_type:
        conditions.append(ScholarshipModel.opportunity_type.ilike(f"%{opportunity_type.strip()}%"))

    total = await db.scalar(select(func.count()).select_from(ScholarshipModel).where(*conditions))
    result = await db.scalars(
        select(ScholarshipModel)
        .where(*conditions)
        .order_by(ScholarshipModel.is_featured.desc(), ScholarshipModel.deadline.asc().nullslast())
        .offset(offset)
        .limit(limit)
    )

    response.headers["Cache-Control"] = FEED_CACHE
    return SuccessEnvelope(
        statusCode=200,
        data=PublicScholarshipListResponse(
            items=[_public_item(item) for item in result.all()],
            total=total or 0,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/{slug}",
    dependencies=[Depends(rate_limit(limit=240, window_seconds=60, scope="public:scholarships:read"))],
    response_model=SuccessEnvelope[PublicScholarshipResponse],
    summary="Read a published scholarship",
)
async def get_scholarship(
    slug: str,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    item = await db.scalar(
        select(ScholarshipModel).where(
            ScholarshipModel.slug == slug,
            ScholarshipModel.is_published.is_(True),
            ScholarshipModel.deleted_at.is_(None),
        )
    )
    if item is None:
        from app.core.exceptions import AppException
        raise AppException(
            code="SCHOLARSHIP_NOT_FOUND",
            status_code=404,
            detail="Published scholarship not found",
        )

    response.headers["Cache-Control"] = DETAIL_CACHE
    return SuccessEnvelope(statusCode=200, data=_public_item(item))
