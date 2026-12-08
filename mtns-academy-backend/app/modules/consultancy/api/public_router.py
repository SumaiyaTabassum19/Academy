from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.consultancy.infrastructure.persistence.models import (
    ConsultancyServiceAssignmentModel,
    ConsultancyServiceModel,
)

from app.core.exceptions import AppException
from app.core.pagination import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    PaginationParams,
)
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.consultancy.api.dependencies import (
    get_list_public_profiles_use_case,
    get_public_profile_use_case,
)
from app.modules.consultancy.api.schemas import (
    PublicInstructorProfileResponse,
    PublicProfileListResponse,
)
from app.modules.consultancy.domain.exceptions import (
    InstructorProfileNotFoundError,
)
from app.modules.consultancy.use_cases.profile_use_cases import (
    GetPublicInstructorProfileUseCase,
    ListPublicInstructorProfilesUseCase,
)


router = APIRouter(
    prefix="/public/consultancy",
    tags=["consultancy-public"],
    route_class=CleanRoute,
)

FEED_CACHE = "public, s-maxage=300, stale-while-revalidate=600"
PROFILE_CACHE = "public, s-maxage=600, stale-while-revalidate=1800"


@router.get(
    "/profiles",
    dependencies=[
        Depends(
            rate_limit(
                limit=120,
                window_seconds=60,
                scope="public:consultancy:list",
            )
        )
    ],
    response_model=SuccessEnvelope[PublicProfileListResponse],
    summary="List published instructor profiles",
)
async def list_public_profiles(
    response: Response,
    search: str | None = Query(default=None, max_length=200),
    country: str | None = Query(default=None, max_length=180),
    university: str | None = Query(default=None, max_length=180),
    specialization: str | None = Query(default=None, max_length=180),
    sort_by: Literal["featured", "experience", "name"] = Query(
        default="featured",
    ),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
    ),
    use_case: ListPublicInstructorProfilesUseCase = Depends(
        get_list_public_profiles_use_case
    ),
):
    profiles, total = await use_case.execute(
        search=search,
        country=country,
        university=university,
        specialization=specialization,
        sort_by=sort_by,
        pagination=PaginationParams(offset=offset, limit=limit),
    )

    response.headers["Cache-Control"] = FEED_CACHE

    return SuccessEnvelope(
        statusCode=200,
        data=PublicProfileListResponse(
            items=[
                PublicInstructorProfileResponse.from_entity(profile)
                for profile in profiles
            ],
            total=total,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/profiles/{slug}",
    dependencies=[
        Depends(
            rate_limit(
                limit=240,
                window_seconds=60,
                scope="public:consultancy:read",
            )
        )
    ],
    response_model=SuccessEnvelope[PublicInstructorProfileResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "No published instructor profile with that slug",
        }
    },
    summary="Get a published instructor profile",
)
async def get_public_profile(
    slug: str,
    response: Response,
    db: AsyncSession = Depends(get_db),
    use_case: GetPublicInstructorProfileUseCase = Depends(
        get_public_profile_use_case
    ),
):
    try:
        profile = await use_case.execute(slug)
    except InstructorProfileNotFoundError as exc:
        raise AppException(
            code="INSTRUCTOR_PROFILE_NOT_FOUND",
            status_code=404,
            detail=str(exc),
        ) from exc

    response.headers["Cache-Control"] = PROFILE_CACHE

    service_result = await db.execute(
        select(ConsultancyServiceModel)
        .outerjoin(
            ConsultancyServiceAssignmentModel,
            ConsultancyServiceAssignmentModel.service_id == ConsultancyServiceModel.id,
        )
        .where(
            ConsultancyServiceModel.is_active.is_(True),
            ConsultancyServiceModel.deleted_at.is_(None),
            or_(
                ConsultancyServiceModel.created_by_user_id == profile.user_id,
                ConsultancyServiceAssignmentModel.instructor_profile_id == profile.id,
            ),
        )
        .distinct()
        .order_by(
            ConsultancyServiceModel.sort_order.asc(),
            ConsultancyServiceModel.name.asc(),
        )
    )
    services = service_result.scalars().all()

    return SuccessEnvelope(
        statusCode=200,
        data=PublicInstructorProfileResponse.from_entity(
            profile,
            services=[
                {
                    "uuid": str(item.uuid),
                    "name": item.name,
                    "slug": item.slug,
                    "category": item.category,
                    "description": item.description,
                    "sort_order": item.sort_order,
                    "default_fee": str(item.default_fee or 0),
                    "currency": item.currency or "BDT",
                    "application_questions": item.application_questions or [],
                }
                for item in services
            ],
        ),
    )

# ================= GUIDANCEHUB_PUBLIC_SERVICE_CATALOG =================

@router.get(
    "/services",
    dependencies=[
        Depends(
            rate_limit(
                limit=120,
                window_seconds=60,
                scope="public:consultancy:services",
            )
        )
    ],
    summary="List active public consultancy services",
)
async def list_public_consultancy_services(
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ConsultancyServiceModel)
        .where(
            ConsultancyServiceModel.is_active.is_(True),
            ConsultancyServiceModel.deleted_at.is_(None),
        )
        .order_by(
            ConsultancyServiceModel.sort_order.asc(),
            ConsultancyServiceModel.name.asc(),
        )
    )
    services = result.scalars().all()

    response.headers["Cache-Control"] = FEED_CACHE

    return SuccessEnvelope(
        statusCode=200,
        data={
            "items": [
                {
                    "uuid": str(item.uuid),
                    "name": item.name,
                    "slug": item.slug,
                    "category": item.category,
                    "description": item.description,
                    "sort_order": item.sort_order,
                    "default_fee": str(item.default_fee or 0),
                    "currency": item.currency or "BDT",
                    "application_questions": item.application_questions or [],
                }
                for item in services
            ],
            "total": len(services),
        },
    )

