from app.modules.course_enrollment.cqrs.query import GetEnrollmentByUuidQuery
from app.modules.course_enrollment.domain.entities import CourseEnrollment
from app.modules.course_enrollment.domain.exceptions import CourseEnrollmentNotFoundError
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository


class GetEnrollmentUseCase:
    def __init__(self, enrollment_repo: ICourseEnrollmentRepository) -> None:
        self.enrollment_repo = enrollment_repo

    async def by_uuid(self, query: GetEnrollmentByUuidQuery) -> CourseEnrollment:
        enrollment = await self.enrollment_repo.get_by_uuid(query.uuid)
        if not enrollment:
            raise CourseEnrollmentNotFoundError(f"Enrollment with uuid '{query.uuid}' not found.")
        return enrollment
