import pytest

from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand, UpdateCourseCategoryCommand
from app.modules.course_category.domain.exceptions import CourseCategoryAlreadyExistsError, CourseCategoryNotFoundError
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase
from app.modules.course_category.use_cases.update_category import UpdateCourseCategoryUseCase


@pytest.mark.asyncio
async def test_update_category_name(category_repo) -> None:
    create = CreateCourseCategoryUseCase(repo=category_repo)
    created = await create.execute(CreateCourseCategoryCommand(name="Old Name"))

    update = UpdateCourseCategoryUseCase(repo=category_repo)
    assert created.category.uuid is not None
    result = await update.execute(UpdateCourseCategoryCommand(uuid=created.category.uuid, name="New Name"))

    assert result.category.name == "New Name"


@pytest.mark.asyncio
async def test_update_category_description(category_repo) -> None:
    create = CreateCourseCategoryUseCase(repo=category_repo)
    created = await create.execute(CreateCourseCategoryCommand(name="Category A"))

    update = UpdateCourseCategoryUseCase(repo=category_repo)
    assert created.category.uuid is not None
    result = await update.execute(UpdateCourseCategoryCommand(uuid=created.category.uuid, description="Updated desc"))

    assert result.category.description == "Updated desc"
    assert result.category.name == "Category A"


@pytest.mark.asyncio
async def test_update_nonexistent_category_raises_error(category_repo) -> None:
    update = UpdateCourseCategoryUseCase(repo=category_repo)
    with pytest.raises(CourseCategoryNotFoundError):
        await update.execute(UpdateCourseCategoryCommand(uuid="nonexistent-uuid", name="X"))


@pytest.mark.asyncio
async def test_update_to_existing_name_raises_conflict(category_repo) -> None:
    create = CreateCourseCategoryUseCase(repo=category_repo)
    await create.execute(CreateCourseCategoryCommand(name="Category One"))
    cat_two = await create.execute(CreateCourseCategoryCommand(name="Category Two"))

    update = UpdateCourseCategoryUseCase(repo=category_repo)
    with pytest.raises(CourseCategoryAlreadyExistsError):
        await update.execute(UpdateCourseCategoryCommand(uuid=cat_two.category.uuid or "", name="Category One"))
