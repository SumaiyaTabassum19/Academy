import pytest
from unittest.mock import AsyncMock

from app.modules.course.cqrs.command import CreateCourseCommand, UpdateCourseCommand
from app.modules.course.domain.entities import Course
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.use_cases.create_course import CreateCourseUseCase
from app.modules.course.use_cases.update_course import UpdateCourseUseCase
from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand
from app.modules.course_category.domain.entities import CourseCategory
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase


async def _setup(course_repo, category_repo) -> tuple[Course, CourseCategory]:
    cat = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Tech"))
    assert cat.category.id is not None
    course = await CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo).execute(
        CreateCourseCommand(name="Original Name", category_ids=[cat.category.id])
    )
    return course.course, cat.category
def _update_use_case(course_repo, category_repo):
    assignment_repo = AsyncMock()
    assignment_repo.list_course_ids_for_user.return_value = []

    rbac_repo = AsyncMock()
    rbac_repo.user_has_role.return_value = False

    return UpdateCourseUseCase(
        course_repo=course_repo,
        category_repo=category_repo,
        assignment_repo=assignment_repo,
        rbac_repo=rbac_repo,
    )

@pytest.mark.asyncio
async def test_update_course_name(course_repo, category_repo) -> None:
    course, _ = await _setup(course_repo, category_repo)
    use_case = _update_use_case(course_repo, category_repo)
    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)

    result = await use_case.execute(UpdateCourseCommand(uuid=course.uuid or "", name="Updated Name"))

    assert result.course.name == "Updated Name"
    assert result.course.slug == "updated-name"


@pytest.mark.asyncio
async def test_update_course_categories(course_repo, category_repo) -> None:
    course, _ = await _setup(course_repo, category_repo)
    cat2 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Design"))
    cat3 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="UX"))
    assert cat2.category.id is not None
    assert cat3.category.id is not None

    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    use_case = _update_use_case(course_repo, category_repo)
    result = await use_case.execute(
        UpdateCourseCommand(uuid=course.uuid or "", category_ids=[cat2.category.id, cat3.category.id])
    )

    assert set(result.course.category_names) == {"Design", "UX"}
    assert len(result.course.category_ids) == 2


@pytest.mark.asyncio
async def test_update_course_status_to_published(course_repo, category_repo) -> None:
    course, _ = await _setup(course_repo, category_repo)
    use_case = _update_use_case(course_repo, category_repo)
    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)

    result = await use_case.execute(UpdateCourseCommand(uuid=course.uuid or "", status="published"))

    assert result.course.status.value == "published"
    assert result.course.is_published is True
    assert result.course.published_at is not None


@pytest.mark.asyncio
async def test_publish_then_archive(course_repo, category_repo) -> None:
    course, _ = await _setup(course_repo, category_repo)
    use_case = _update_use_case(course_repo, category_repo)
    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)

    await use_case.execute(UpdateCourseCommand(uuid=course.uuid or "", status="published"))
    result = await use_case.execute(UpdateCourseCommand(uuid=course.uuid or "", status="archived"))

    assert result.course.status.value == "archived"


@pytest.mark.asyncio
async def test_update_nonexistent_course_raises_error(course_repo, category_repo) -> None:
    use_case = _update_use_case(course_repo, category_repo)
    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    with pytest.raises(CourseNotFoundError):
        await use_case.execute(UpdateCourseCommand(uuid="bad-uuid", name="X"))


@pytest.mark.asyncio
async def test_update_course_content_and_meta(course_repo, category_repo) -> None:
    course, _ = await _setup(course_repo, category_repo)
    use_case = _update_use_case(course_repo, category_repo)
    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)

    result = await use_case.execute(
        UpdateCourseCommand(
            uuid=course.uuid or "", content={"modules": [{"title": "Intro"}]}, meta={"level": "advanced"}, duration=90
        )
    )

    assert result.course.content == {"modules": [{"title": "Intro"}]}
    assert result.course.meta == {"level": "advanced"}
    assert result.course.duration == 90


@pytest.mark.asyncio
async def test_update_rejects_a_non_owner(course_repo, category_repo) -> None:
    """Holding course:update is not enough — the course must be yours."""
    from app.core.authorization import ForbiddenError
    from app.modules.user.domain.entities import User

    saved = await course_repo.create(Course(name="Owned", slug="owned", instructor=7))
    use_case = _update_use_case(course_repo, category_repo)
    # use_case = UpdateCourseUseCase(course_repo=course_repo, category_repo=category_repo)

    stranger = User(id=9, uuid="u", username="u")
    with pytest.raises(ForbiddenError):
        await use_case.execute(UpdateCourseCommand(uuid=saved.uuid, name="Hijacked", actor=stranger))

    owner = User(id=7, uuid="o", username="o")
    result = await use_case.execute(UpdateCourseCommand(uuid=saved.uuid, name="Renamed", actor=owner))
    assert result.course.name == "Renamed"

    admin = User(id=99, uuid="a", username="a", is_superuser=True)
    result = await use_case.execute(UpdateCourseCommand(uuid=saved.uuid, name="By Admin", actor=admin))
    assert result.course.name == "By Admin"
