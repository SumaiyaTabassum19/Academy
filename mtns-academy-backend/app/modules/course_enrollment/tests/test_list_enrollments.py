import pytest

from app.modules.course.domain.entities import Course
from app.modules.course_enrollment.cqrs.command import EnrollStudentCommand
from app.modules.course_enrollment.cqrs.query import ListEnrollmentsQuery
from app.modules.course_enrollment.domain.entities import EnrollmentStatus
from app.modules.course_enrollment.use_cases.enroll_student import EnrollStudentUseCase
from app.modules.course_enrollment.use_cases.list_enrollments import ListEnrollmentsUseCase
from app.modules.user.domain.entities import User
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber


async def _seed(enrollment_repo, course_repo, user_repo, price_repo) -> tuple[Course, Course, User, User]:
    c1 = await course_repo.create(Course(name="Course A", slug="course-a", category_ids=[1]))
    c2 = await course_repo.create(Course(name="Course B", slug="course-b", category_ids=[1]))
    s1 = await user_repo.create(
        User(
            email=Email("s1@example.com"),
            hashed_password=HashedPassword("h"),
            phone_number=PhoneNumber("+1000000001"),
            username="s1",
        )
    )
    s2 = await user_repo.create(
        User(
            email=Email("s2@example.com"),
            hashed_password=HashedPassword("h"),
            phone_number=PhoneNumber("+1000000002"),
            username="s2",
        )
    )
    enroll = EnrollStudentUseCase(
        enrollment_repo=enrollment_repo, course_repo=course_repo, user_repo=user_repo, price_repo=price_repo
    )
    assert c1.id is not None
    assert c2.id is not None
    assert s1.id is not None
    assert s2.id is not None
    await enroll.execute(EnrollStudentCommand(course_id=c1.id, student_id=s1.id))
    await enroll.execute(EnrollStudentCommand(course_id=c1.id, student_id=s2.id))
    await enroll.execute(EnrollStudentCommand(course_id=c2.id, student_id=s1.id))
    return c1, c2, s1, s2


@pytest.mark.asyncio
async def test_list_all_enrollments(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    await _seed(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = ListEnrollmentsUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(ListEnrollmentsQuery())

    assert result.page.total == 3
    assert len(result.page.items) == 3


@pytest.mark.asyncio
async def test_filter_by_course_id(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    c1, _, _, _ = await _seed(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = ListEnrollmentsUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(ListEnrollmentsQuery(course_id=c1.id))

    assert result.page.total == 2
    assert all(e.course_id == c1.id for e in result.page.items)


@pytest.mark.asyncio
async def test_filter_by_student_id(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    _, _, s1, _ = await _seed(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = ListEnrollmentsUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(ListEnrollmentsQuery(student_id=s1.id))

    assert result.page.total == 2
    assert all(e.student_id == s1.id for e in result.page.items)


@pytest.mark.asyncio
async def test_filter_by_enrollment_status(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    await _seed(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = ListEnrollmentsUseCase(enrollment_repo=enrollment_repo)
    # result = await use_case.execute(ListEnrollmentsQuery(enrollment_status=EnrollmentStatus.PENDING.value))
    result = await use_case.execute(
        ListEnrollmentsQuery(enrollment_status=EnrollmentStatus.ACTIVE.value)
        )
    assert result.page.total == 3


@pytest.mark.asyncio
async def test_pagination(enrollment_repo, course_repo, user_repo, price_repo) -> None:
    from app.core.pagination import PaginationParams

    await _seed(enrollment_repo, course_repo, user_repo, price_repo)
    use_case = ListEnrollmentsUseCase(enrollment_repo=enrollment_repo)
    result = await use_case.execute(ListEnrollmentsQuery(pagination=PaginationParams(offset=0, limit=2)))

    assert len(result.page.items) == 2
    assert result.page.total == 3
