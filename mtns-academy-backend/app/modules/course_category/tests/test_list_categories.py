import pytest

from app.core.pagination import PaginationParams
from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand
from app.modules.course_category.cqrs.query import ListCourseCategoriesQuery
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase
from app.modules.course_category.use_cases.list_categories import ListCourseCategoriesUseCase


@pytest.mark.asyncio
async def test_list_categories_empty(category_repo) -> None:
    use_case = ListCourseCategoriesUseCase(repo=category_repo)
    result = await use_case.execute(ListCourseCategoriesQuery())

    assert result.page.total == 0
    assert result.page.items == []


@pytest.mark.asyncio
async def test_list_categories_returns_all(category_repo) -> None:
    create = CreateCourseCategoryUseCase(repo=category_repo)
    await create.execute(CreateCourseCategoryCommand(name="Alpha"))
    await create.execute(CreateCourseCategoryCommand(name="Beta"))
    await create.execute(CreateCourseCategoryCommand(name="Gamma"))

    use_case = ListCourseCategoriesUseCase(repo=category_repo)
    result = await use_case.execute(ListCourseCategoriesQuery())

    assert result.page.total == 3
    assert len(result.page.items) == 3


@pytest.mark.asyncio
async def test_list_categories_pagination(category_repo) -> None:
    create = CreateCourseCategoryUseCase(repo=category_repo)
    for i in range(5):
        await create.execute(CreateCourseCategoryCommand(name=f"Category {i}"))

    use_case = ListCourseCategoriesUseCase(repo=category_repo)
    result = await use_case.execute(ListCourseCategoriesQuery(pagination=PaginationParams(offset=0, limit=2)))

    assert result.page.total == 5
    assert len(result.page.items) == 2
