import pytest

from app.core.pagination import PaginationParams
from app.modules.course.cqrs.command import CreateCourseCommand
from app.modules.course.cqrs.query import ListCoursesQuery
from app.modules.course.use_cases.create_course import CreateCourseUseCase
from app.modules.course.use_cases.list_courses import ListCoursesUseCase
from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase


@pytest.mark.asyncio
async def test_list_courses_empty(course_repo, category_repo) -> None:
    use_case = ListCoursesUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(ListCoursesQuery())

    assert result.page.total == 0
    assert result.page.items == []


@pytest.mark.asyncio
async def test_list_courses_returns_all(course_repo, category_repo) -> None:
    cat = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Category X"))
    assert cat.category.id is not None
    create = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    await create.execute(CreateCourseCommand(name="Course A", category_ids=[cat.category.id]))
    await create.execute(CreateCourseCommand(name="Course B", category_ids=[cat.category.id]))

    use_case = ListCoursesUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(ListCoursesQuery())

    assert result.page.total == 2
    assert all("Category X" in c.category_names for c in result.page.items)


@pytest.mark.asyncio
async def test_list_courses_filter_by_category(course_repo, category_repo) -> None:
    cat1 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Cat One"))
    cat2 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Cat Two"))
    assert cat1.category.id is not None
    assert cat2.category.id is not None
    create = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    await create.execute(CreateCourseCommand(name="Course in One", category_ids=[cat1.category.id]))
    await create.execute(CreateCourseCommand(name="Course in Two", category_ids=[cat2.category.id]))

    use_case = ListCoursesUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(ListCoursesQuery(category_id=cat1.category.id))

    assert result.page.total == 1
    assert result.page.items[0].name == "Course in One"


@pytest.mark.asyncio
async def test_list_courses_filter_by_shared_category(course_repo, category_repo) -> None:
    cat1 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Shared"))
    cat2 = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="Other"))
    assert cat1.category.id is not None
    assert cat2.category.id is not None
    create = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    await create.execute(
        CreateCourseCommand(name="Multi-cat Course", category_ids=[cat1.category.id, cat2.category.id])
    )
    await create.execute(CreateCourseCommand(name="Single-cat Course", category_ids=[cat1.category.id]))
    await create.execute(CreateCourseCommand(name="Other Course", category_ids=[cat2.category.id]))

    use_case = ListCoursesUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(ListCoursesQuery(category_id=cat1.category.id))

    assert result.page.total == 2


@pytest.mark.asyncio
async def test_list_courses_pagination(course_repo, category_repo) -> None:
    cat = await CreateCourseCategoryUseCase(repo=category_repo).execute(CreateCourseCategoryCommand(name="All Courses"))
    assert cat.category.id is not None
    create = CreateCourseUseCase(course_repo=course_repo, category_repo=category_repo)
    for i in range(5):
        await create.execute(CreateCourseCommand(name=f"Course {i}", category_ids=[cat.category.id]))

    use_case = ListCoursesUseCase(course_repo=course_repo, category_repo=category_repo)
    result = await use_case.execute(ListCoursesQuery(pagination=PaginationParams(offset=0, limit=3)))

    assert result.page.total == 5
    assert len(result.page.items) == 3
