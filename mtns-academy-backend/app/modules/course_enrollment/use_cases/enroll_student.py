
from app.modules.course.domain.interfaces import ICoursePriceRepository, ICourseRepository
from app.modules.course_enrollment.cqrs.command import EnrollStudentCommand
from app.modules.course_enrollment.cqrs.result import EnrollStudentResult
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    PaymentType,
)
from app.modules.course_enrollment.domain.exceptions import (
    CourseEnrollmentAlreadyExistsError,
    EnrollmentCourseNotFoundError,
    EnrollmentStudentNotFoundError,
)
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.user.domain.interfaces import IUserRepository


class EnrollStudentUseCase:
    def __init__(
        self,
        enrollment_repo: ICourseEnrollmentRepository,
        course_repo: ICourseRepository,
        user_repo: IUserRepository,
        price_repo: ICoursePriceRepository,
    ) -> None:
        self.enrollment_repo = enrollment_repo
        self.course_repo = course_repo
        self.user_repo = user_repo
        self.price_repo = price_repo

    async def execute(self, command: EnrollStudentCommand) -> EnrollStudentResult:
        course = await self.course_repo.get_by_id(command.course_id)
        if not course:
            raise EnrollmentCourseNotFoundError(
                f"Course with id '{command.course_id}' does not exist."
            )

        student = await self.user_repo.get_by_id(command.student_id)
        if not student:
            raise EnrollmentStudentNotFoundError(
                f"Student with id '{command.student_id}' does not exist."
            )

        existing = await self.enrollment_repo.get_by_course_and_student(
            command.course_id,
            command.student_id,
        )
        if existing:
            raise CourseEnrollmentAlreadyExistsError(
                f"Student '{command.student_id}' is already enrolled "
                f"in course '{command.course_id}'."
            )

        enrollment = CourseEnrollment(
            course_id=command.course_id,
            student_id=command.student_id,
            payment_type=PaymentType(command.payment_type),
            promo_used=command.promo_used,
        )

        await self._freeze_price(enrollment, command.course_id)

        # Free courses do not require payment, so activate immediately.
        # Paid courses remain pending until payment is confirmed.
        if enrollment.payment_type is PaymentType.FREE:
            enrollment.activate()

        saved = await self.enrollment_repo.create(enrollment)

        return EnrollStudentResult(enrollment=saved)

    async def _freeze_price(
        self,
        enrollment: CourseEnrollment,
        course_id: int,
    ) -> None:
        """Freeze the active course price on the enrollment.

        No active price means the course is free.
        Paid enrollments remain pending until payment confirmation.
        """
        price = await self.price_repo.get_active_for_course(course_id)

        if price is None:
            enrollment.payment_type = PaymentType.FREE
            return

        breakdown = price.breakdown()

        enrollment.price_id = price.id
        enrollment.currency = breakdown.currency.value
        enrollment.unit_price = breakdown.unit_price
        enrollment.discount_amount = breakdown.discount_amount
        enrollment.vat_amount = breakdown.vat_amount
        enrollment.tax_amount = breakdown.tax_amount
        enrollment.service_charge_amount = breakdown.service_charge_amount
        enrollment.total_amount = breakdown.total_amount

        if breakdown.is_free:
            enrollment.payment_type = PaymentType.FREE
