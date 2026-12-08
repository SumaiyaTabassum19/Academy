import pytest

from app.modules.course.domain.entities import Course
from app.modules.course_enrollment.cqrs.command import EnrollStudentCommand
from app.modules.course_enrollment.domain.entities import EnrollmentStatus, PaymentStatus, PaymentType
from app.modules.course_enrollment.domain.exceptions import (
    CourseEnrollmentAlreadyExistsError,
    EnrollmentCourseNotFoundError,
    EnrollmentStudentNotFoundError,
)
from app.modules.course_enrollment.use_cases.enroll_student import EnrollStudentUseCase
from app.modules.user.domain.entities import User
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber


async def _create_course(course_repo, category_id: int = 1) -> Course:
    course = Course(name="Python Basics", slug="python-basics", category_ids=[category_id])
    return await course_repo.create(course)


async def _create_user(user_repo, email: str = "student@example.com") -> User:
    user = User(
        email=Email(email),
        hashed_password=HashedPassword("hashed"),
        phone_number=PhoneNumber("+1234567890"),
        username="student1",
    )
    return await user_repo.create(user)


# @pytest.mark.asyncio
# async def test_enroll_student_success(enrollment_repo, course_repo, user_repo, price_repo) -> None:
#     course = await _create_course(course_repo)
#     student = await _create_user(user_repo)
#     assert course.id is not None
#     assert student.id is not None
#     assert result.enrollment.enrollment_status == EnrollmentStatus.ACTIVE

#     use_case = EnrollStudentUseCase(
#         enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
#     )
#     result = await use_case.execute(EnrollStudentCommand(course_id=course.id, student_id=student.id))

#     assert result.enrollment.uuid is not None
#     assert result.enrollment.course_id == course.id
#     assert result.enrollment.student_id == student.id
#     assert result.enrollment.enrollment_status == EnrollmentStatus.PENDING
#     assert result.enrollment.payment_status == PaymentStatus.PENDING
#     # The requested payment_type was "paid", but the course carries no active
#     # price, so there is nothing to charge and the enrolment is free.
#     # test_price_snapshot.py covers the priced path.
#     assert result.enrollment.payment_type == PaymentType.FREE
#     assert result.enrollment.total_amount is None
@pytest.mark.asyncio
async def test_enroll_student_success(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    course = await _create_course(course_repo)
    student = await _create_user(user_repo)
    assert course.id is not None
    assert student.id is not None

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo,
        course_repo=course_repo,
        user_repo=user_repo,
        price_repo=price_repo,
    )

    result = await use_case.execute(
        EnrollStudentCommand(course_id=course.id, student_id=student.id)
    )

    assert result.enrollment.uuid is not None
    assert result.enrollment.course_id == course.id
    assert result.enrollment.student_id == student.id
    assert result.enrollment.enrollment_status == EnrollmentStatus.ACTIVE
    assert result.enrollment.payment_status == PaymentStatus.PENDING
    assert result.enrollment.payment_type == PaymentType.FREE
    assert result.enrollment.total_amount is None

@pytest.mark.asyncio
async def test_enroll_student_free_with_promo(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    course = await _create_course(course_repo)
    student = await _create_user(user_repo)
    assert course.id is not None
    assert student.id is not None

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    result = await use_case.execute(
        EnrollStudentCommand(course_id=course.id, student_id=student.id, payment_type="free", promo_used="SAVE50")
    )

    assert result.enrollment.payment_type == PaymentType.FREE
    assert result.enrollment.promo_used == "SAVE50"


@pytest.mark.asyncio
async def test_enroll_nonexistent_course_raises_error(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    student = await _create_user(user_repo)
    assert student.id is not None

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    with pytest.raises(EnrollmentCourseNotFoundError):
        await use_case.execute(EnrollStudentCommand(course_id=9999, student_id=student.id))


@pytest.mark.asyncio
async def test_enroll_nonexistent_student_raises_error(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    course = await _create_course(course_repo)
    assert course.id is not None

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    with pytest.raises(EnrollmentStudentNotFoundError):
        await use_case.execute(EnrollStudentCommand(course_id=course.id, student_id=9999))


@pytest.mark.asyncio
async def test_duplicate_enrollment_raises_error(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    course = await _create_course(course_repo)
    student = await _create_user(user_repo)
    assert course.id is not None
    assert student.id is not None

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    await use_case.execute(EnrollStudentCommand(course_id=course.id, student_id=student.id))

    with pytest.raises(CourseEnrollmentAlreadyExistsError):
        await use_case.execute(EnrollStudentCommand(course_id=course.id, student_id=student.id))
