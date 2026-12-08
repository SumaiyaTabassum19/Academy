import pytest

from app.modules.course.cqrs.command import CreateCourseCommand
from app.modules.course.domain.exceptions import CourseAlreadyExistsError, InvalidCourseCategoryError
from app.modules.course.use_cases.create_course import CreateCourseUseCase
from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase


@pytest.mark.asyncio
async def test_create_course_success(course_repo, category_repo) -> None:
    cat = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Programming"))
    assert cat.category.id is not None

    use_case = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(CreateCourseCommand(name="Python Basics", category_ids=[cat.category.id]))

    assert result.course.uuid is not None
    assert result.course.name == "Python Basics"
    assert result.course.slug == "python-basics"
    assert cat.category.id in result.course.category_ids
    assert "Programming" in result.course.category_names
    assert result.course.status.value == "draft"
    assert result.course.is_published is False


@pytest.mark.asyncio
async def test_create_course_multiple_categories(course_repo, category_repo) -> None:
    cat1 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Backend"))
    cat2 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Python"))
    assert cat1.category.id is not None
    assert cat2.category.id is not None

    use_case = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(
        CreateCourseCommand(name="Django REST", category_ids=[cat1.category.id, cat2.category.id])
    )

    assert len(result.course.category_ids) == 2
    assert set(result.course.category_names) == {"Backend", "Python"}


@pytest.mark.asyncio
async def test_create_course_invalid_category_raises_error(course_repo, category_repo) -> None:
    use_case = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    with pytest.raises(InvalidCourseCategoryError):
        await use_case.execute(CreateCourseCommand(name="Some Course", category_ids=[9999]))


@pytest.mark.asyncio
async def test_create_duplicate_name_raises_error(course_repo, category_repo) -> None:
    cat = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Design"))
    assert cat.category.id is not None
    use_case = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    await use_case.execute(CreateCourseCommand(name="Intro to Design", category_ids=[cat.category.id]))

    with pytest.raises(CourseAlreadyExistsError):
        await use_case.execute(CreateCourseCommand(name="Intro to Design", category_ids=[cat.category.id]))


@pytest.mark.asyncio
async def test_create_course_with_all_fields(course_repo, category_repo) -> None:
    cat = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Finance"))
    assert cat.category.id is not None
    use_case = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(
        CreateCourseCommand(
            name="Stock Market 101",
            category_ids=[cat.category.id],
            description="Learn stocks.",
            instructor=1,
            created_by=2,
            duration=120,
            demo_video_url="https://example.com/demo",
            content={"modules": []},
            meta={"level": "beginner"},
        )
    )

    assert result.course.instructor == 1
    assert result.course.created_by == 2
    assert result.course.duration == 120
    assert result.course.demo_video_url == "https://example.com/demo"
    assert result.course.content == {"modules": []}
    assert result.course.meta == {"level": "beginner"}
