import pytest

from app.modules.course.domain.entities import Course
from app.modules.course_enrollment.cqrs.command import (
    CancelEnrollmentCommand,
    EnrollStudentCommand,
    UpdateEnrollmentCommand,
)
from app.modules.course_enrollment.domain.entities import EnrollmentStatus, PaymentStatus, PaymentType
from app.modules.course_enrollment.domain.exceptions import (
    CourseEnrollmentNotFoundError,
    InvalidEnrollmentStatusTransitionError,
)
from app.modules.course_enrollment.use_cases.cancel_enrollment import CancelEnrollmentUseCase
from app.modules.course_enrollment.use_cases.enroll_student import EnrollStudentUseCase
from app.modules.course_enrollment.use_cases.update_enrollment import UpdateEnrollmentUseCase
from app.modules.user.domain.entities import User
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber


async def _enroll(enrollment_repo, course_repo, user_repo, price_repo):
    course = await course_repo.create(Course(name="Test Course", slug="test-course", category_ids=[1]))
    student = await user_repo.create(
        User(
            email=Email("student@example.com"),
            hashed_password=HashedPassword("h"),
            phone_number=PhoneNumber("+1234567890"),
            username="student",
        )
    )
    assert course.id is not None
    assert student.id is not None
    enroll = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    result = await enroll.execute(EnrollStudentCommand(course_id=course.id, student_id=student.id))
    return result.enrollment


@pytest.mark.asyncio
async def test_update_enrollment_status(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    enrollment = await _enroll(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = UpdateEnrollmentUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(
        UpdateEnrollmentCommand(uuid=enrollment.uuid, enrollment_status=EnrollmentStatus.ACTIVE.value)
    )
    assert result.enrollment.enrollment_status == EnrollmentStatus.ACTIVE


@pytest.mark.asyncio
async def test_update_payment_status(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    enrollment = await _enroll(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = UpdateEnrollmentUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(
        UpdateEnrollmentCommand(uuid=enrollment.uuid, payment_status=PaymentStatus.PAID.value)
    )
    assert result.enrollment.payment_status == PaymentStatus.PAID


@pytest.mark.asyncio
async def test_update_payment_type_and_promo(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    enrollment = await _enroll(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = UpdateEnrollmentUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(
        UpdateEnrollmentCommand(uuid=enrollment.uuid, payment_type=PaymentType.FREE.value, promo_used="PROMO10")
    )
    assert result.enrollment.payment_type == PaymentType.FREE
    assert result.enrollment.promo_used == "PROMO10"


@pytest.mark.asyncio
async def test_update_nonexistent_enrollment_raises_error(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    use_case = UpdateEnrollmentUseCase(enrollment_repo=enrollment_repo)
    with pytest.raises(CourseEnrollmentNotFoundError):
        await use_case.execute(UpdateEnrollmentCommand(uuid="nonexistent-uuid"))


@pytest.mark.asyncio
async def test_cancel_enrollment(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    enrollment = await _enroll(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = CancelEnrollmentUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(CancelEnrollmentCommand(uuid=enrollment.uuid))
    assert result.enrollment.enrollment_status == EnrollmentStatus.CANCELLED


@pytest.mark.asyncio
async def test_cancel_already_cancelled_raises_error(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    enrollment = await _enroll(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = CancelEnrollmentUseCase(enrollment_repo=enrollment_repo)
    await use_case.execute(CancelEnrollmentCommand(uuid=enrollment.uuid))

    with pytest.raises(InvalidEnrollmentStatusTransitionError):
        await use_case.execute(CancelEnrollmentCommand(uuid=enrollment.uuid))
