from app.modules.course_enrollment.cqrs.command import CancelEnrollmentCommand
from app.modules.course_enrollment.cqrs.result import CancelEnrollmentResult
from app.modules.course_enrollment.domain.exceptions import CourseEnrollmentNotFoundError
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository


class CancelEnrollmentUseCase:
    def __init__(self, enrollment_repo: ICourseEnrollmentRepository) -> None:
        self.enrollment_repo = enrollment_repo

    async def execute(self, command: CancelEnrollmentCommand) -> CancelEnrollmentResult:
        enrollment = await self.enrollment_repo.get_by_uuid(command.uuid)
        if not enrollment:
            raise CourseEnrollmentNotFoundError(f"Enrollment with uuid '{command.uuid}' not found.")

        enrollment.cancel()
        updated = await self.enrollment_repo.update(enrollment)
        return CancelEnrollmentResult(enrollment=updated)
