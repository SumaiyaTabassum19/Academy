from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.event_bus import IEventBus
from app.modules.course.domain.interfaces import ICoursePriceRepository, ICourseRepository
from app.modules.course.infrastructure.persistence.repository import (
    SQLAlchemyCoursePriceRepository,
    SQLAlchemyCourseRepository,
)
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository, ILessonProgressRepository
from app.modules.course_enrollment.infrastructure.persistence.repository import (
    SQLAlchemyCourseEnrollmentRepository,
    SQLAlchemyLessonProgressRepository,
)
from app.modules.course_enrollment.use_cases.cancel_enrollment import CancelEnrollmentUseCase
from app.modules.course_enrollment.use_cases.enroll_student import EnrollStudentUseCase
from app.modules.course_enrollment.use_cases.get_enrollment import GetEnrollmentUseCase
from app.modules.course_enrollment.use_cases.lesson_access import LessonAccessUseCase
from app.modules.course_enrollment.use_cases.list_enrollments import ListEnrollmentsUseCase
from app.modules.course_enrollment.use_cases.update_enrollment import UpdateEnrollmentUseCase
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository

from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository


async def get_enrollment_repo(db: AsyncSession = Depends(get_db)) -> ICourseEnrollmentRepository:
    return SQLAlchemyCourseEnrollmentRepository(db)


async def get_course_repo(db: AsyncSession = Depends(get_db)) -> ICourseRepository:
    return SQLAlchemyCourseRepository(db)


async def get_user_repo(db: AsyncSession = Depends(get_db)) -> IUserRepository:
    return SQLAlchemyUserRepository(db)

async def get_rbac_repo(db: AsyncSession = Depends(get_db)) -> IRbacRepository:
    return SQLAlchemyRbacRepository(db)

def get_event_bus(request: Request) -> IEventBus:
    return request.app.state.event_bus


async def get_price_repo(db: AsyncSession = Depends(get_db)) -> ICoursePriceRepository:
    return SQLAlchemyCoursePriceRepository(db)


async def get_enroll_student_use_case(
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    course_repo: ICourseRepository = Depends(get_course_repo),
    user_repo: IUserRepository = Depends(get_user_repo),
    price_repo: ICoursePriceRepository = Depends(get_price_repo),
) -> EnrollStudentUseCase:
    return EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )


async def get_update_enrollment_use_case(
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
) -> UpdateEnrollmentUseCase:
    return UpdateEnrollmentUseCase(enrollment_repo=enrollment_repo)


async def get_cancel_enrollment_use_case(
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
) -> CancelEnrollmentUseCase:
    return CancelEnrollmentUseCase(enrollment_repo=enrollment_repo)


async def get_enrollment_query_use_case(
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
) -> GetEnrollmentUseCase:
    return GetEnrollmentUseCase(enrollment_repo=enrollment_repo)


async def get_list_enrollments_use_case(
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
) -> ListEnrollmentsUseCase:
    return ListEnrollmentsUseCase(enrollment_repo=enrollment_repo)


async def get_progress_repo(db: AsyncSession = Depends(get_db)) -> ILessonProgressRepository:
    return SQLAlchemyLessonProgressRepository(db)


async def get_lesson_access_use_case(
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    course_repo: ICourseRepository = Depends(get_course_repo),
    progress_repo: ILessonProgressRepository = Depends(get_progress_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> LessonAccessUseCase:
    return LessonAccessUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, progress_repo=progress_repo, event_bus=event_bus
    )
