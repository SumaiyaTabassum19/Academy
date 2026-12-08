from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    LessonProgress,
    LessonProgressStatus,
    PaymentStatus,
)
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository, ILessonProgressRepository
from app.modules.course_enrollment.infrastructure.persistence.mapper import (
    map_progress_to_domain,
    map_to_domain,
    map_to_persistence,
)
from app.modules.course_enrollment.infrastructure.persistence.models import CourseEnrollmentModel, LessonProgressModel


class SQLAlchemyCourseEnrollmentRepository(ICourseEnrollmentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, enrollment_id: int) -> CourseEnrollment | None:
        orm = await self.session.get(CourseEnrollmentModel, enrollment_id)
        return map_to_domain(orm) if orm else None

    async def get_by_uuid(self, uuid: str) -> CourseEnrollment | None:
        stmt = select(CourseEnrollmentModel).where(CourseEnrollmentModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def get_by_course_and_student(self, course_id: int, student_id: int) -> CourseEnrollment | None:
        stmt = select(CourseEnrollmentModel).where(
            CourseEnrollmentModel.course_id == course_id, CourseEnrollmentModel.student_id == student_id
        )
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def create(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        orm = map_to_persistence(enrollment)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_to_domain(orm)

    async def update(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        orm = map_to_persistence(enrollment)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_to_domain(merged)

    async def list_all(
        self,
        course_id: int | None = None,
        student_id: int | None = None,
        enrollment_status: EnrollmentStatus | None = None,
        payment_status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseEnrollment], int]:
        base = select(CourseEnrollmentModel)

        if course_id is not None:
            base = base.where(CourseEnrollmentModel.course_id == course_id)
        if student_id is not None:
            base = base.where(CourseEnrollmentModel.student_id == student_id)
        if enrollment_status is not None:
            base = base.where(CourseEnrollmentModel.enrollment_status == enrollment_status.value)
        if payment_status is not None:
            base = base.where(CourseEnrollmentModel.payment_status == payment_status.value)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = base.order_by(CourseEnrollmentModel.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        orm_list = result.scalars().all()

        return [map_to_domain(e) for e in orm_list], total


class SQLAlchemyLessonProgressRepository(ILessonProgressRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert(self, progress: LessonProgress) -> LessonProgress:
        """Insert or update the single row for this (enrollment, lesson).

        Uses ON CONFLICT rather than a read-then-write, so two concurrent
        completions of the same lesson cannot both insert.
        """
        stmt = (
            pg_insert(LessonProgressModel)
            .values(
                enrollment_id=progress.enrollment_id,
                lesson_key=progress.lesson_key,
                status=progress.status.value,
                completed_at=progress.completed_at,
            )
            .on_conflict_do_update(
                constraint="uq_lesson_progress_enrollment_lesson",
                set_={"status": progress.status.value, "completed_at": progress.completed_at},
            )
            .returning(LessonProgressModel)
        )
        orm = (await self.session.execute(stmt)).scalar_one()
        await self.session.flush()
        return map_progress_to_domain(orm)

    async def list_for_enrollment(self, enrollment_id: int) -> list[LessonProgress]:
        stmt = select(LessonProgressModel).where(LessonProgressModel.enrollment_id == enrollment_id)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_progress_to_domain(r) for r in rows]

    async def completed_count(self, enrollment_id: int) -> int:
        stmt = select(func.count()).where(
            LessonProgressModel.enrollment_id == enrollment_id,
            LessonProgressModel.status == LessonProgressStatus.COMPLETED.value,
        )
        return int((await self.session.execute(stmt)).scalar_one())
