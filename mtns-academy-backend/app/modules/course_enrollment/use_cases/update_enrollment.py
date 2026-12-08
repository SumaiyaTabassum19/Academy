from app.modules.course_enrollment.cqrs.command import UpdateEnrollmentCommand
from app.modules.course_enrollment.cqrs.result import UpdateEnrollmentResult
from app.modules.course_enrollment.domain.entities import EnrollmentStatus, PaymentStatus, PaymentType
from app.modules.course_enrollment.domain.exceptions import (
    CourseEnrollmentNotFoundError,
    InvalidEnrollmentStatusTransitionError,
)
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository


class UpdateEnrollmentUseCase:
    def __init__(self, enrollment_repo: ICourseEnrollmentRepository) -> None:
        self.enrollment_repo = enrollment_repo

    async def execute(self, command: UpdateEnrollmentCommand) -> UpdateEnrollmentResult:
        enrollment = await self.enrollment_repo.get_by_uuid(command.uuid)
        if not enrollment:
            raise CourseEnrollmentNotFoundError(f"Enrollment with uuid '{command.uuid}' not found.")

        if command.enrollment_status is not None:
            new_status = EnrollmentStatus(command.enrollment_status)
            try:
                if new_status == EnrollmentStatus.ACTIVE:
                    enrollment.activate()
                elif new_status == EnrollmentStatus.COMPLETED:
                    enrollment.complete()
                elif new_status == EnrollmentStatus.CANCELLED:
                    enrollment.cancel()
                else:
                    enrollment.enrollment_status = new_status
            except InvalidEnrollmentStatusTransitionError:
                raise

        if command.payment_status is not None:
            new_payment_status = PaymentStatus(command.payment_status)
            if new_payment_status == PaymentStatus.PAID:
                enrollment.mark_paid()
            elif new_payment_status == PaymentStatus.REFUNDED:
                enrollment.mark_refunded()
            else:
                enrollment.payment_status = new_payment_status

        if command.payment_type is not None:
            enrollment.payment_type = PaymentType(command.payment_type)

        if command.promo_used is not None:
            enrollment.promo_used = command.promo_used or None

        updated = await self.enrollment_repo.update(enrollment)
        return UpdateEnrollmentResult(enrollment=updated)
