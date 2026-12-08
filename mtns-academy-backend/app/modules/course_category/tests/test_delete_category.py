import pytest

from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand, DeleteCourseCategoryCommand
from app.modules.course_category.domain.exceptions import CourseCategoryNotFoundError
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase
from app.modules.course_category.use_cases.delete_category import DeleteCourseCategoryUseCase


@pytest.mark.asyncio
async def test_delete_category_success(category_repo) -> None:
    create = CreateCourseCategoryUseCase(repo=category_repo)
    created = await create.execute(CreateCourseCategoryCommand(name="To Delete"))

    delete = DeleteCourseCategoryUseCase(repo=category_repo)
    assert created.category.uuid is not None
    result = await delete.execute(DeleteCourseCategoryCommand(uuid=created.category.uuid))

    assert result.category.uuid == created.category.uuid

    remaining = await category_repo.get_by_uuid(created.category.uuid or "")
    assert remaining is None


@pytest.mark.asyncio
async def test_delete_nonexistent_category_raises_error(category_repo) -> None:
    delete = DeleteCourseCategoryUseCase(repo=category_repo)
    with pytest.raises(CourseCategoryNotFoundError):
        await delete.execute(DeleteCourseCategoryCommand(uuid="bad-uuid"))
