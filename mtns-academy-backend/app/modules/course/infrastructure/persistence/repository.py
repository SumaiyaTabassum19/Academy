
from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.core.pagination import PaginationParams
from app.modules.course.domain.entities import Course, CoursePrice, CourseStatus
from app.modules.course.domain.interfaces import (
    ICoursePriceRepository,
    ICourseRepository,
    IPublicCourseRepository,
)
from app.modules.course.infrastructure.persistence.mapper import (
    map_price_to_domain,
    map_price_to_persistence,
    map_to_domain,
    map_to_persistence,
)
from app.modules.course.infrastructure.persistence.review_model import CourseReviewModel
from app.modules.course_enrollment.infrastructure.persistence.models import CourseEnrollmentModel
from app.modules.course.infrastructure.persistence.models import (
    CourseModel,
    CoursePriceModel,
    course_category_map,
)
from app.modules.course_category.infrastructure.persistence.models import (
    CourseCategoryModel,
)


class SQLAlchemyCourseRepository(ICourseRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _sync_categories(
        self,
        orm: CourseModel,
        category_ids: list[int],
    ) -> None:
        cat_models = []

        for cid in category_ids:
            cat = await self.session.get(CourseCategoryModel, cid)
            if cat:
                cat_models.append(cat)

        orm.categories = cat_models

    async def get_by_id(self, course_id: int) -> Course | None:
        orm = await self.session.get(CourseModel, course_id)
        return map_to_domain(orm) if orm else None

    async def get_by_uuid(self, uuid: str) -> Course | None:
        stmt = select(CourseModel).where(
        CourseModel.uuid == uuid,
        CourseModel.deleted_at.is_(None),
    )
        result = await self.session.execute(stmt)
        orm = result.unique().scalar_one_or_none()
        
        return map_to_domain(orm) if orm else None

    async def get_by_slug(self, slug: str) -> Course | None:
        stmt = select(CourseModel).where(CourseModel.slug == slug)
        result = await self.session.execute(stmt)
        orm = result.unique().scalar_one_or_none()

        return map_to_domain(orm) if orm else None

    async def create(self, course: Course) -> Course:
        orm = map_to_persistence(course)

        await self._sync_categories(orm, course.category_ids)

        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)

        return map_to_domain(orm)

    async def update(self, course: Course) -> Course:
        assert course.id is not None

        orm = await self.session.get(CourseModel, course.id)

        if orm is None:
            return course

        orm.name = course.name
        orm.slug = course.slug
        orm.description = course.description
        orm.instructor = course.instructor
        orm.created_by = course.created_by
        orm.teaching_assistant = course.teaching_assistant
        orm.content = course.content
        orm.duration = course.duration
        orm.demo_video_url = course.demo_video_url
        orm.published_at = course.published_at
        orm.is_published = course.is_published
        orm.status = course.status.value if course.status else "draft"
        orm.meta = course.meta

        await self._sync_categories(orm, course.category_ids)

        await self.session.flush()
        await self.session.refresh(orm)

        return map_to_domain(orm)

    async def delete(self, uuid: str) -> None:
        course = await self.get_by_uuid(uuid)

        if course and course.id:
            orm = await self.session.get(CourseModel, course.id)

            if orm:
                await self.session.delete(orm)
                await self.session.flush()

    async def list_all(
        self,
        category_id: int | None = None,
        status: CourseStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
        course_ids: list[int] | None = None,
    ) -> tuple[list[Course], int]:
        base = select(CourseModel).where(
            CourseModel.deleted_at.is_(None)
        )

        if course_ids is not None:
            base = base.where(CourseModel.id.in_(course_ids))

        if category_id is not None:
            subq = select(course_category_map.c.course_id).where(
                course_category_map.c.category_id == category_id
            )
            base = base.where(CourseModel.id.in_(subq))

        if status:
            base = base.where(CourseModel.status == status.value)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            base.order_by(CourseModel.created_at.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )

        result = await self.session.execute(stmt)
        orm_list = result.scalars().unique().all()

        return [map_to_domain(course) for course in orm_list], total


class SQLAlchemyCoursePriceRepository(ICoursePriceRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_active_for_course(
        self,
        course_id: int,
    ) -> CoursePrice | None:
        stmt = select(CoursePriceModel).where(
            CoursePriceModel.course_id == course_id,
            CoursePriceModel.is_active.is_(True),
            CoursePriceModel.deleted_at.is_(None),
        )

        orm = (await self.session.execute(stmt)).scalar_one_or_none()

        return map_price_to_domain(orm) if orm else None

    async def get_by_id(self, price_id: int) -> CoursePrice | None:
        orm = await self.session.get(CoursePriceModel, price_id)

        return map_price_to_domain(orm) if orm else None

    async def list_for_course(self, course_id: int) -> list[CoursePrice]:
        stmt = (
            select(CoursePriceModel)
            .where(CoursePriceModel.course_id == course_id)
            .order_by(CoursePriceModel.effective_from.desc())
        )

        rows = (await self.session.execute(stmt)).scalars().all()

        return [map_price_to_domain(row) for row in rows]

    async def supersede(
        self,
        course_id: int,
        price: CoursePrice,
    ) -> CoursePrice:
        now = datetime.now(UTC)

        current = (
            await self.session.execute(
                select(CoursePriceModel).where(
                    CoursePriceModel.course_id == course_id,
                    CoursePriceModel.is_active.is_(True),
                    CoursePriceModel.deleted_at.is_(None),
                )
            )
        ).scalar_one_or_none()

        if current is not None:
            current.is_active = False
            current.effective_to = now

            await self.session.flush()

        orm = map_price_to_persistence(price)
        orm.effective_from = now

        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)

        return map_price_to_domain(orm)


class SQLAlchemyPublicCourseRepository(IPublicCourseRepository):
    """Hard-filtered to what an anonymous visitor may see."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_public_metrics(self, course_ids: list[int]) -> dict[int, dict]:
        if not course_ids:
            return {}

        metrics = {
            course_id: {"enrolled_count": 0, "average_rating": None, "review_count": 0}
            for course_id in course_ids
        }

        enrollment_rows = await self.session.execute(
            select(
                CourseEnrollmentModel.course_id,
                func.count(func.distinct(CourseEnrollmentModel.student_id)),
            )
            .where(CourseEnrollmentModel.course_id.in_(course_ids))
            .where(CourseEnrollmentModel.enrollment_status.in_(("active", "completed")))
            .where(CourseEnrollmentModel.payment_status == "paid")
            .where(CourseEnrollmentModel.deleted_at.is_(None))
            .group_by(CourseEnrollmentModel.course_id)
        )
        for course_id, count in enrollment_rows.all():
            metrics[course_id]["enrolled_count"] = int(count or 0)

        review_rows = await self.session.execute(
            select(
                CourseReviewModel.course_id,
                func.avg(CourseReviewModel.rating),
                func.count(CourseReviewModel.id),
            )
            .where(CourseReviewModel.course_id.in_(course_ids))
            .where(CourseReviewModel.deleted_at.is_(None))
            .group_by(CourseReviewModel.course_id)
        )
        for course_id, average, count in review_rows.all():
            metrics[course_id]["average_rating"] = round(float(average), 2) if average is not None else None
            metrics[course_id]["review_count"] = int(count or 0)

        return metrics

    def _visible(self) -> Select[tuple[CourseModel]]:
        return (
            select(CourseModel)
            .where(CourseModel.deleted_at.is_(None))
            .where(CourseModel.status == CourseStatus.PUBLISHED.value)
        )

    async def get_published_by_slug(self, slug: str) -> Course | None:
        result = await self.session.execute(
            self._visible().where(CourseModel.slug == slug)
        )

        orm = result.unique().scalar_one_or_none()

        return map_to_domain(orm) if orm else None

    async def list_published(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Course], int]:
        base = self._visible()

        if category_slug:
            base = base.where(
                CourseModel.id.in_(
                    select(course_category_map.c.course_id)
                    .join(
                        CourseCategoryModel,
                        CourseCategoryModel.id
                        == course_category_map.c.category_id,
                    )
                    .where(CourseCategoryModel.slug == category_slug)
                )
            )

        if search:
            term = f"%{search.lower()}%"

            base = base.where(
                or_(
                    func.lower(CourseModel.name).like(term),
                    func.lower(CourseModel.description).like(term),
                )
            )

        total = (
            await self.session.execute(
                select(func.count()).select_from(base.subquery())
            )
        ).scalar_one()

        stmt = (
            base.order_by(CourseModel.published_at.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )

        result = await self.session.execute(stmt)

        return [
            map_to_domain(course)
            for course in result.unique().scalars().all()
        ], total
