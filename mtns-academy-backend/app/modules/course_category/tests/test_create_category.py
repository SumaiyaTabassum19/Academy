import pytest

from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand
from app.modules.course_category.domain.exceptions import CourseCategoryAlreadyExistsError
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase


@pytest.mark.asyncio
async def test_create_category_success(category_repo) -> None:
    use_case = CreateCourseCategoryUseCase(repo=category_repo)
    command = CreateCourseCategoryCommand(name="Web Development", description="All about the web.")

    result = await use_case.execute(command)

    assert result.category.uuid is not None
    assert result.category.name == "Web Development"
    assert result.category.description == "All about the web."


@pytest.mark.asyncio
async def test_create_category_without_description(category_repo) -> None:
    use_case = CreateCourseCategoryUseCase(repo=category_repo)
    command = CreateCourseCategoryCommand(name="Data Science")

    result = await use_case.execute(command)

    assert result.category.description is None
    assert result.category.name == "Data Science"


@pytest.mark.asyncio
async def test_create_duplicate_category_raises_error(category_repo) -> None:
    use_case = CreateCourseCategoryUseCase(repo=category_repo)
    await use_case.execute(CreateCourseCategoryCommand(name="DevOps"))

    with pytest.raises(CourseCategoryAlreadyExistsError):
        await use_case.execute(CreateCourseCategoryCommand(name="DevOps"))


@pytest.mark.asyncio
async def test_create_category_stores_id_and_uuid(category_repo) -> None:
    use_case = CreateCourseCategoryUseCase(repo=category_repo)
    result = await use_case.execute(CreateCourseCategoryCommand(name="Machine Learning"))

    assert result.category.id is not None
    assert result.category.uuid is not None
