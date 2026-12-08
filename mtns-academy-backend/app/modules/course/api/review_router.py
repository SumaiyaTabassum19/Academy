from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_authenticated_user
from app.core.database import get_db
from app.modules.course.infrastructure.persistence.models import CourseModel
from app.modules.course.infrastructure.persistence.review_model import CourseReviewModel
from app.modules.course_enrollment.infrastructure.persistence.models import CourseEnrollmentModel
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository
from app.modules.user.domain.entities import User

router = APIRouter(prefix="/course-reviews", tags=["course-reviews"])


class ReviewInput(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ReviewOutput(BaseModel):
    uuid: str
    course_uuid: str
    rating: int
    comment: str | None


async def _eligible_course(course_uuid: UUID, user: User, db: AsyncSession) -> int:
    if user.id is None:
        raise HTTPException(status_code=403, detail="Active student account required.")

    if not await SQLAlchemyRbacRepository(db).user_has_role(user.id, "student"):
        raise HTTPException(status_code=403, detail="STUDENT_ROLE_REQUIRED")

    course_id = await db.scalar(
        select(CourseModel.id)
        .where(CourseModel.uuid == course_uuid)
        .where(CourseModel.status == "published")
        .where(CourseModel.deleted_at.is_(None))
    )
    if course_id is None:
        raise HTTPException(status_code=404, detail="Course not found.")

    enrollment_id = await db.scalar(
        select(CourseEnrollmentModel.id)
        .where(CourseEnrollmentModel.course_id == course_id)
        .where(CourseEnrollmentModel.student_id == user.id)
        .where(CourseEnrollmentModel.enrollment_status.in_(("active", "completed")))
        .where(
            or_(
                CourseEnrollmentModel.payment_status == "paid",
                CourseEnrollmentModel.payment_type == "free",
            )
        )
        .where(CourseEnrollmentModel.deleted_at.is_(None))
        .limit(1)
    )
    if enrollment_id is None:
        raise HTTPException(status_code=403, detail="ELIGIBLE_ENROLLMENT_REQUIRED")
    return course_id


@router.get("/{course_uuid}", response_model=list[ReviewOutput])
async def list_public_course_reviews(
    course_uuid: UUID,
    db: AsyncSession = Depends(get_db),
):
    course_id = await db.scalar(
        select(CourseModel.id)
        .where(CourseModel.uuid == course_uuid)
        .where(CourseModel.status == "published")
        .where(CourseModel.deleted_at.is_(None))
    )
    if course_id is None:
        raise HTTPException(status_code=404, detail="Course not found.")

    reviews = (await db.scalars(
        select(CourseReviewModel)
        .where(CourseReviewModel.course_id == course_id)
        .where(CourseReviewModel.deleted_at.is_(None))
        .order_by(CourseReviewModel.id.desc())
        .limit(50)
    )).all()

    return [
        ReviewOutput(
            uuid=str(review.uuid),
            course_uuid=str(course_uuid),
            rating=review.rating,
            comment=review.comment,
        )
        for review in reviews
    ]


@router.get("/{course_uuid}/me", response_model=ReviewOutput | None)
async def get_my_course_review(
    course_uuid: UUID,
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    course_id = await _eligible_course(course_uuid, user, db)
    review = await db.scalar(
        select(CourseReviewModel)
        .where(CourseReviewModel.course_id == course_id)
        .where(CourseReviewModel.student_id == user.id)
        .where(CourseReviewModel.deleted_at.is_(None))
    )
    if review is None:
        return None
    return ReviewOutput(
        uuid=str(review.uuid), course_uuid=str(course_uuid),
        rating=review.rating, comment=review.comment,
    )


@router.put("/{course_uuid}/me", response_model=ReviewOutput)
async def upsert_my_course_review(
    course_uuid: UUID,
    payload: ReviewInput,
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    course_id = await _eligible_course(course_uuid, user, db)
    review = await db.scalar(
        select(CourseReviewModel)
        .where(CourseReviewModel.course_id == course_id)
        .where(CourseReviewModel.student_id == user.id)
        .where(CourseReviewModel.deleted_at.is_(None))
    )
    comment = payload.comment.strip() if payload.comment else None
    if review is None:
        review = CourseReviewModel(
            course_id=course_id, student_id=user.id,
            rating=payload.rating, comment=comment,
        )
        db.add(review)
    else:
        review.rating = payload.rating
        review.comment = comment

    await db.commit()
    await db.refresh(review)
    return ReviewOutput(
        uuid=str(review.uuid), course_uuid=str(course_uuid),
        rating=review.rating, comment=review.comment,
    )
