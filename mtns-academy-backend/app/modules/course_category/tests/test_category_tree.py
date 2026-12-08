"""The slug, type, and parent columns added in migration 0018."""

import pytest

from app.modules.course_category.cqrs.command import (
    CreateCourseCategoryCommand,
    DeleteCourseCategoryCommand,
    UpdateCourseCategoryCommand,
)
from app.modules.course_category.cqrs.query import ListCourseCategoriesQuery
from app.modules.course_category.domain.entities import CourseCategoryType
from app.modules.course_category.domain.exceptions import CourseCategoryCycleError, CourseCategoryHasChildrenError
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase
from app.modules.course_category.use_cases.delete_category import DeleteCourseCategoryUseCase
from app.modules.course_category.use_cases.list_categories import ListCourseCategoriesUseCase
from app.modules.course_category.use_cases.update_category import UpdateCourseCategoryUseCase


async def _create(repo, name, type=CourseCategoryType.ACADEMIC, parent_uuid=None):
    return (
        await CreateCourseCategoryUseCase(repo).execute(
            CreateCourseCategoryCommand(name=name, type=type, parent_uuid=parent_uuid)
        )
    ).category


@pytest.mark.asyncio
async def test_a_category_gets_a_slug_and_defaults_to_academic(category_repo) -> None:
    category = await _create(category_repo, "Data Science")

    assert category.slug == "data-science"
    assert category.type is CourseCategoryType.ACADEMIC


@pytest.mark.asyncio
async def test_colliding_slugs_are_suffixed(category_repo) -> None:
    """The exact case migration 0018's SQL backfill has to survive."""
    first = await _create(category_repo, "C++ Basics")
    second = await _create(category_repo, "C Basics")

    assert (first.slug, second.slug) == ("c-basics", "c-basics-2")


@pytest.mark.asyncio
async def test_the_two_service_lines_are_filterable(category_repo) -> None:
    await _create(category_repo, "HSC Physics", CourseCategoryType.ACADEMIC)
    await _create(category_repo, "IELTS Prep", CourseCategoryType.PROFESSIONAL)

    result = await ListCourseCategoriesUseCase(category_repo).execute(
        ListCourseCategoriesQuery(type=CourseCategoryType.PROFESSIONAL)
    )
    assert [c.name for c in result.page.items] == ["IELTS Prep"]


@pytest.mark.asyncio
async def test_a_category_cannot_move_inside_its_own_subtree(category_repo) -> None:
    root = await _create(category_repo, "Sciences")
    child = await _create(category_repo, "Physics", parent_uuid=root.uuid)

    with pytest.raises(CourseCategoryCycleError):
        await UpdateCourseCategoryUseCase(category_repo).execute(
            UpdateCourseCategoryCommand(uuid=root.uuid or "", parent_uuid=child.uuid)
        )


@pytest.mark.asyncio
async def test_deleting_a_parent_is_refused(category_repo) -> None:
    root = await _create(category_repo, "Sciences")
    await _create(category_repo, "Physics", parent_uuid=root.uuid)

    with pytest.raises(CourseCategoryHasChildrenError):
        await DeleteCourseCategoryUseCase(category_repo).execute(DeleteCourseCategoryCommand(uuid=root.uuid or ""))


@pytest.mark.asyncio
async def test_omitting_the_parent_leaves_it_alone(category_repo) -> None:
    root = await _create(category_repo, "Sciences")
    child = await _create(category_repo, "Physics", parent_uuid=root.uuid)

    result = await UpdateCourseCategoryUseCase(category_repo).execute(
        UpdateCourseCategoryCommand(uuid=child.uuid or "", description="Mechanics and more")
    )
    assert result.category.parent_id == root.id


@pytest.mark.asyncio
async def test_roots_only_hides_subcategories(category_repo) -> None:
    root = await _create(category_repo, "Sciences")
    await _create(category_repo, "Physics", parent_uuid=root.uuid)

    result = await ListCourseCategoriesUseCase(category_repo).execute(ListCourseCategoriesQuery(roots_only=True))
    assert [c.name for c in result.page.items] == ["Sciences"]
