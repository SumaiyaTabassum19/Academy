from app.core.pagination import Page
from app.modules.course_enrollment.cqrs.query import ListEnrollmentsQuery
from app.modules.course_enrollment.cqrs.result import ListEnrollmentsResult
from app.modules.course_enrollment.domain.entities import CourseEnrollment, EnrollmentStatus, PaymentStatus
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository


class ListEnrollmentsUseCase:
    def __init__(self, enrollment_repo: ICourseEnrollmentRepository) -> None:
        self.enrollment_repo = enrollment_repo

    async def execute(self, query: ListEnrollmentsQuery) -> ListEnrollmentsResult:
        enrollment_status = EnrollmentStatus(query.enrollment_status) if query.enrollment_status else None
        payment_status = PaymentStatus(query.payment_status) if query.payment_status else None

        enrollments, total = await self.enrollment_repo.list_all(
            course_id=query.course_id,
            student_id=query.student_id,
            enrollment_status=enrollment_status,
            payment_status=payment_status,
            pagination=query.pagination,
        )

        page: Page[CourseEnrollment] = Page(
            items=enrollments, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListEnrollmentsResult(page=page)
