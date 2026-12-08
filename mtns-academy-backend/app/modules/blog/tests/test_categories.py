"""Blog taxonomy: slugs, the tree, and the two ways a tree goes wrong."""

import pytest

from app.modules.blog.cqrs.command import (
    CreateBlogCategoryCommand,
    DeleteBlogCategoryCommand,
    UpdateBlogCategoryCommand,
)
from app.modules.blog.cqrs.query import ListBlogCategoriesQuery
from app.modules.blog.domain.exceptions import (
    BlogCategoryAlreadyExistsError,
    BlogCategoryCycleError,
    BlogCategoryHasChildrenError,
    BlogCategoryNotFoundError,
)
from app.modules.blog.use_cases.categories import (
    CreateBlogCategoryUseCase,
    DeleteBlogCategoryUseCase,
    ListBlogCategoriesUseCase,
    UpdateBlogCategoryUseCase,
)


async def _create(repo, name, parent_uuid=None):
    return (
        await CreateBlogCategoryUseCase(repo).execute(CreateBlogCategoryCommand(name=name, parent_uuid=parent_uuid))
    ).category


@pytest.mark.asyncio
async def test_a_category_gets_a_slug(category_repo) -> None:
    assert (await _create(category_repo, "Study Abroad")).slug == "study-abroad"


@pytest.mark.asyncio
async def test_two_names_that_reduce_to_one_slug_are_both_kept(category_repo) -> None:
    first = await _create(category_repo, "C++ Basics")
    second = await _create(category_repo, "C Basics")

    assert first.slug == "c-basics"
    assert second.slug == "c-basics-2"


@pytest.mark.asyncio
async def test_a_duplicate_name_is_refused(category_repo) -> None:
    await _create(category_repo, "Admissions")

    with pytest.raises(BlogCategoryAlreadyExistsError):
        await _create(category_repo, "Admissions")


@pytest.mark.asyncio
async def test_a_subcategory_records_its_parent(category_repo) -> None:
    parent = await _create(category_repo, "Study Abroad")
    child = await _create(category_repo, "Scholarships", parent_uuid=parent.uuid)

    assert child.parent_id == parent.id


@pytest.mark.asyncio
async def test_an_unknown_parent_is_refused(category_repo) -> None:
    with pytest.raises(BlogCategoryNotFoundError):
        await _create(category_repo, "Orphan", parent_uuid="does-not-exist")


@pytest.mark.asyncio
async def test_a_category_cannot_be_its_own_parent(category_repo) -> None:
    category = await _create(category_repo, "Admissions")

    with pytest.raises(BlogCategoryCycleError):
        await UpdateBlogCategoryUseCase(category_repo).execute(
            UpdateBlogCategoryCommand(uuid=category.uuid or "", parent_uuid=category.uuid)
        )


@pytest.mark.asyncio
async def test_a_category_cannot_move_inside_its_own_subtree(category_repo) -> None:
    """The cycle that matters: a category inside its own subtree can never be
    listed, so it can never be edited back out through the API."""
    root = await _create(category_repo, "Study Abroad")
    child = await _create(category_repo, "Scholarships", parent_uuid=root.uuid)
    grandchild = await _create(category_repo, "Chevening", parent_uuid=child.uuid)

    with pytest.raises(BlogCategoryCycleError):
        await UpdateBlogCategoryUseCase(category_repo).execute(
            UpdateBlogCategoryCommand(uuid=root.uuid or "", parent_uuid=grandchild.uuid)
        )


@pytest.mark.asyncio
async def test_a_category_can_be_promoted_to_a_root(category_repo) -> None:
    root = await _create(category_repo, "Study Abroad")
    child = await _create(category_repo, "Scholarships", parent_uuid=root.uuid)

    result = await UpdateBlogCategoryUseCase(category_repo).execute(
        UpdateBlogCategoryCommand(uuid=child.uuid or "", parent_uuid=None)
    )
    assert result.category.parent_id is None


@pytest.mark.asyncio
async def test_omitting_the_parent_leaves_it_alone(category_repo) -> None:
    """`None` means "make this a root", so "leave it alone" needs its own value."""
    root = await _create(category_repo, "Study Abroad")
    child = await _create(category_repo, "Scholarships", parent_uuid=root.uuid)

    result = await UpdateBlogCategoryUseCase(category_repo).execute(
        UpdateBlogCategoryCommand(uuid=child.uuid or "", description="Funding options")
    )
    assert result.category.parent_id == root.id


@pytest.mark.asyncio
async def test_renaming_moves_the_slug(category_repo) -> None:
    category = await _create(category_repo, "Study Abroad")

    result = await UpdateBlogCategoryUseCase(category_repo).execute(
        UpdateBlogCategoryCommand(uuid=category.uuid or "", name="Overseas Study")
    )
    assert result.category.slug == "overseas-study"


@pytest.mark.asyncio
async def test_a_no_op_rename_does_not_walk_the_slug(category_repo) -> None:
    """`slug_taken` excludes the row itself, or re-saving would give it -2."""
    category = await _create(category_repo, "Study Abroad")

    result = await UpdateBlogCategoryUseCase(category_repo).execute(
        UpdateBlogCategoryCommand(uuid=category.uuid or "", name="Study Abroad")
    )
    assert result.category.slug == "study-abroad"


@pytest.mark.asyncio
async def test_deleting_a_parent_is_refused(category_repo) -> None:
    """The FK is ON DELETE SET NULL, so the children would survive as orphaned
    roots — a silent reshape of the tree."""
    root = await _create(category_repo, "Study Abroad")
    await _create(category_repo, "Scholarships", parent_uuid=root.uuid)

    with pytest.raises(BlogCategoryHasChildrenError):
        await DeleteBlogCategoryUseCase(category_repo).execute(DeleteBlogCategoryCommand(uuid=root.uuid or ""))


@pytest.mark.asyncio
async def test_deleting_a_leaf_works(category_repo) -> None:
    category = await _create(category_repo, "Admissions")

    await DeleteBlogCategoryUseCase(category_repo).execute(DeleteBlogCategoryCommand(uuid=category.uuid or ""))
    assert category_repo.store == {}


@pytest.mark.asyncio
async def test_roots_only_hides_subcategories(category_repo) -> None:
    root = await _create(category_repo, "Study Abroad")
    await _create(category_repo, "Scholarships", parent_uuid=root.uuid)

    result = await ListBlogCategoriesUseCase(category_repo).execute(ListBlogCategoriesQuery(roots_only=True))
    assert [c.name for c in result.page.items] == ["Study Abroad"]
