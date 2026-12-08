"""The price snapshot is the correctness hinge of the money path.

Once a student enrols, what they were charged must stay fixed. If a later price
edit could rewrite it, every historical payment becomes unreconcilable and a
refund six weeks later has no defensible amount.
"""

from decimal import Decimal

import pytest

from app.core.money import Currency
from app.modules.course.domain.entities import Course, CoursePrice
from app.modules.course_enrollment.cqrs.command import EnrollStudentCommand
from app.modules.course_enrollment.domain.entities import PaymentType
from app.modules.course_enrollment.use_cases.enroll_student import EnrollStudentUseCase
from app.modules.user.domain.entities import User
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber


def _price(course_id: int, **kwargs) -> CoursePrice:
    defaults = dict(
        course_id=course_id,
        actual_price=Decimal("5000"),
        discount_price=Decimal("4000"),
        vat_percent=Decimal("15"),
        tax_percent=Decimal("5"),
        service_charge=Decimal("50"),
    )
    defaults.update(kwargs)
    return CoursePrice(**defaults)  # type: ignore[arg-type]


async def _setup(course_repo, user_repo):
    course = await course_repo.create(Course(name="Priced", slug="priced"))
    student = await user_repo.create(
        User(
            email=Email("student@example.com"),
            hashed_password=HashedPassword("hashed"),
            phone_number=PhoneNumber("+1234567890"),
            username="student1",
        )
    )
    return course, student


@pytest.mark.asyncio
async def test_enrolment_freezes_the_full_breakdown(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    course, student = await _setup(course_repo, user_repo)
    await price_repo.supersede(course.id, _price(course.id))

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    result = await use_case.execute(
        EnrollStudentCommand(course_id=course.id, student_id=student.id, payment_type="paid")
    )

    e = result.enrollment
    assert e.currency == Currency.BDT.value
    assert e.unit_price == Decimal("5000")
    assert e.discount_amount == Decimal("1000.00")
    assert e.vat_amount == Decimal("600.00")  # 15% of the 4000 discounted base
    assert e.tax_amount == Decimal("200.00")  # 5% of the same base
    assert e.service_charge_amount == Decimal("50.00")
    assert e.total_amount == Decimal("4850.00")


@pytest.mark.asyncio
async def test_changing_the_price_does_not_rewrite_an_existing_enrolment(
    enrollment_repo, course_repo, user_repo, price_repo
) -> None:
    course, student = await _setup(course_repo, user_repo)
    await price_repo.supersede(course.id, _price(course.id))

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    sold = await use_case.execute(EnrollStudentCommand(course_id=course.id, student_id=student.id, payment_type="paid"))
    original_total = sold.enrollment.total_amount
    original_price_id = sold.enrollment.price_id

    # The course doubles in price the next day.
    await price_repo.supersede(course.id, _price(course.id, actual_price=Decimal("10000"), discount_price=None))

    stored = await enrollment_repo.get_by_id(sold.enrollment.id)
    assert stored.total_amount == original_total == Decimal("4850.00")
    assert stored.price_id == original_price_id
    # And the superseded row is still there to reconcile against.
    assert len(await price_repo.list_for_course(course.id)) == 2


@pytest.mark.asyncio
async def test_a_course_with_no_price_enrols_as_free(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    course, student = await _setup(course_repo, user_repo)

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    result = await use_case.execute(
        EnrollStudentCommand(course_id=course.id, student_id=student.id, payment_type="paid")
    )

    assert result.enrollment.payment_type == PaymentType.FREE
    assert result.enrollment.total_amount is None
    assert result.enrollment.price_id is None


@pytest.mark.asyncio
async def test_a_zero_total_enrols_as_free(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    """A 100% discount is a free course, not a paid one costing nothing."""
    course, student = await _setup(course_repo, user_repo)
    await price_repo.supersede(
        course.id,
        _price(
            course.id,
            actual_price=Decimal("5000"),
            discount_price=Decimal("0"),
            vat_percent=Decimal("0"),
            tax_percent=Decimal("0"),
            service_charge=Decimal("0"),
        ),
    )

    use_case = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    result = await use_case.execute(
        EnrollStudentCommand(course_id=course.id, student_id=student.id, payment_type="paid")
    )

    assert result.enrollment.total_amount == Decimal("0.00")
    assert result.enrollment.payment_type == PaymentType.FREE
