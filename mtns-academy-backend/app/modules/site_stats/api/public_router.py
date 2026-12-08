from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.course_enrollment.infrastructure.persistence.models import (
    CourseEnrollmentModel,
)
from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
)
from app.modules.rd_services.infrastructure.persistence.models import (
    RDServiceRequestModel,
)


router = APIRouter(
    prefix="/public",
    tags=["Public Site Statistics"],
    route_class=CleanRoute,
)


class PublicSiteStatsResponse(BaseModel):
    enrollments_total: int
    it_service_people_total: int
    rd_service_people_total: int


@router.get(
    "/site-stats",
    response_model=SuccessEnvelope[PublicSiteStatsResponse],
)
async def get_public_site_stats(
    db: AsyncSession = Depends(get_db),
):
    enrollment_result = await db.execute(
        select(func.count(CourseEnrollmentModel.id)).where(
            CourseEnrollmentModel.deleted_at.is_(None),
            CourseEnrollmentModel.enrollment_status.in_(("active", "completed")),
        )
    )

    it_people_result = await db.execute(
        select(func.count(func.distinct(ITServiceRequestModel.email))).where(
            ITServiceRequestModel.deleted_at.is_(None),
            ITServiceRequestModel.status == "completed",
        )
    )

    rd_people_result = await db.execute(
        select(func.count(func.distinct(RDServiceRequestModel.email))).where(
            RDServiceRequestModel.deleted_at.is_(None),
            RDServiceRequestModel.status == "completed",
        )
    )

    return SuccessEnvelope(
        statusCode=200,
        data=PublicSiteStatsResponse(
            enrollments_total=enrollment_result.scalar_one() or 0,
            it_service_people_total=it_people_result.scalar_one() or 0,
            rd_service_people_total=rd_people_result.scalar_one() or 0,
        ),
    )