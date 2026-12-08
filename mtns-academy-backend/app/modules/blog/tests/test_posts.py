"""Post lifecycle, authorship, and what the public read side can reach."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.blog.cqrs.command import (
    CreateBlogCategoryCommand,
    CreateBlogPostCommand,
    DeleteBlogPostCommand,
    PublishBlogPostCommand,
    UnpublishBlogPostCommand,
    UpdateBlogPostCommand,
)
from app.modules.blog.cqrs.query import GetPublishedPostBySlugQuery, ListPublishedPostsQuery
from app.modules.blog.domain.entities import BlogPostStatus
from app.modules.blog.domain.exceptions import (
    BlogPostAlreadyPublishedError,
    BlogPostNotFoundError,
    BlogPostNotPublishedError,
    NotPostAuthorError,
)
from app.modules.blog.use_cases.categories import CreateBlogCategoryUseCase
from app.modules.blog.use_cases.posts import (
    CreateBlogPostUseCase,
    DeleteBlogPostUseCase,
    PublishBlogPostUseCase,
    UnpublishBlogPostUseCase,
    UpdateBlogPostUseCase,
)
from app.modules.blog.use_cases.public_posts import GetPublishedPostUseCase, ListPublishedPostsUseCase

AUTHOR = 7
SOMEONE_ELSE = 99


async def _create(post_repo, category_repo, title="Admission Guide", author_id=AUTHOR, category_uuids=None):
    result = await CreateBlogPostUseCase(post_repo, category_repo).execute(
        CreateBlogPostCommand(
            title=title,
            content="Body.",
            author_id=author_id,
            excerpt="How to apply.",
            category_uuids=category_uuids or [],
        )
    )
    return result.post


async def _publish(post_repo, post, actor_id=AUTHOR, editor=False, at=None):
    return (
        await PublishBlogPostUseCase(post_repo).execute(
            PublishBlogPostCommand(uuid=post.uuid or "", actor_id=actor_id, actor_is_editor=editor, scheduled_for=at)
        )
    ).post


@pytest.mark.asyncio
async def test_a_new_post_is_a_draft(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)

    assert post.status is BlogPostStatus.DRAFT
    assert post.published_at is None
    assert post.slug == "admission-guide"


@pytest.mark.asyncio
async def test_two_posts_may_share_a_title(post_repo, category_repo) -> None:
    """Unlike a course, a title legitimately repeats across years."""
    first = await _create(post_repo, category_repo, title="2026 Admission Guide")
    second = await _create(post_repo, category_repo, title="2026 Admission Guide")

    assert first.slug == "2026-admission-guide"
    assert second.slug == "2026-admission-guide-2"


@pytest.mark.asyncio
async def test_a_draft_is_invisible_to_the_public(post_repo, category_repo, public_repo) -> None:
    await _create(post_repo, category_repo)

    page = await ListPublishedPostsUseCase(public_repo).execute(ListPublishedPostsQuery())
    assert page.page.items == []

    with pytest.raises(BlogPostNotFoundError):
        await GetPublishedPostUseCase(public_repo).execute(GetPublishedPostBySlugQuery(slug="admission-guide"))


@pytest.mark.asyncio
async def test_publishing_makes_a_post_readable(post_repo, category_repo, public_repo) -> None:
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)

    found = await GetPublishedPostUseCase(public_repo).execute(
        GetPublishedPostBySlugQuery(slug="admission-guide", count_view=False)
    )
    assert found.title == "Admission Guide"
    assert found.published_at is not None


@pytest.mark.asyncio
async def test_a_scheduled_post_stays_hidden_until_its_time(post_repo, category_repo, public_repo) -> None:
    """Scheduling is not publishing. The read side must apply the clock too, or
    scheduling leaks the post the moment it is set."""
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post, at=datetime.now(UTC) + timedelta(days=1))

    assert post_repo.store[post.id].status is BlogPostStatus.SCHEDULED
    page = await ListPublishedPostsUseCase(public_repo).execute(ListPublishedPostsQuery())
    assert page.page.items == []


@pytest.mark.asyncio
async def test_a_post_scheduled_in_the_past_is_visible(post_repo, category_repo, public_repo) -> None:
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)
    post_repo.store[post.id].published_at = datetime.now(UTC) - timedelta(hours=1)

    page = await ListPublishedPostsUseCase(public_repo).execute(ListPublishedPostsQuery())
    assert [p.title for p in page.page.items] == ["Admission Guide"]


@pytest.mark.asyncio
async def test_publishing_twice_is_refused(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)

    with pytest.raises(BlogPostAlreadyPublishedError):
        await _publish(post_repo, post_repo.store[post.id])


@pytest.mark.asyncio
async def test_unpublishing_removes_it_from_the_public_feed(post_repo, category_repo, public_repo) -> None:
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)

    await UnpublishBlogPostUseCase(post_repo).execute(UnpublishBlogPostCommand(uuid=post.uuid or "", actor_id=AUTHOR))

    assert (await ListPublishedPostsUseCase(public_repo).execute(ListPublishedPostsQuery())).page.items == []


@pytest.mark.asyncio
async def test_unpublishing_keeps_the_original_publish_date(post_repo, category_repo) -> None:
    """Re-publishing must not silently jump the post to the top of the feed."""
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)
    original = post_repo.store[post.id].published_at

    await UnpublishBlogPostUseCase(post_repo).execute(UnpublishBlogPostCommand(uuid=post.uuid or "", actor_id=AUTHOR))
    assert post_repo.store[post.id].published_at == original


@pytest.mark.asyncio
async def test_unpublishing_a_draft_is_refused(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)

    with pytest.raises(BlogPostNotPublishedError):
        await UnpublishBlogPostUseCase(post_repo).execute(
            UnpublishBlogPostCommand(uuid=post.uuid or "", actor_id=AUTHOR)
        )


@pytest.mark.asyncio
async def test_a_contributor_cannot_edit_someone_elses_post(post_repo, category_repo) -> None:
    """`blog:update` is global, so ownership has to be checked in the use case."""
    post = await _create(post_repo, category_repo)

    with pytest.raises(NotPostAuthorError):
        await UpdateBlogPostUseCase(post_repo, category_repo).execute(
            UpdateBlogPostCommand(uuid=post.uuid or "", actor_id=SOMEONE_ELSE, title="Hijacked")
        )


@pytest.mark.asyncio
async def test_an_editor_can_edit_someone_elses_post(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)

    result = await UpdateBlogPostUseCase(post_repo, category_repo).execute(
        UpdateBlogPostCommand(
            uuid=post.uuid or "", actor_id=SOMEONE_ELSE, actor_is_editor=True, title="Edited by staff"
        )
    )
    assert result.post.title == "Edited by staff"


@pytest.mark.asyncio
async def test_a_contributor_cannot_publish_someone_elses_post(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)

    with pytest.raises(NotPostAuthorError):
        await _publish(post_repo, post, actor_id=SOMEONE_ELSE)


@pytest.mark.asyncio
async def test_a_contributor_cannot_delete_someone_elses_post(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)

    with pytest.raises(NotPostAuthorError):
        await DeleteBlogPostUseCase(post_repo).execute(
            DeleteBlogPostCommand(uuid=post.uuid or "", actor_id=SOMEONE_ELSE)
        )


@pytest.mark.asyncio
async def test_renaming_a_draft_moves_its_slug(post_repo, category_repo) -> None:
    post = await _create(post_repo, category_repo)

    result = await UpdateBlogPostUseCase(post_repo, category_repo).execute(
        UpdateBlogPostCommand(uuid=post.uuid or "", actor_id=AUTHOR, title="Counselling Guide")
    )
    assert result.post.slug == "counselling-guide"


@pytest.mark.asyncio
async def test_renaming_a_published_post_keeps_its_slug(post_repo, category_repo) -> None:
    """A published slug is a live URL; renaming the title must not break links."""
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)

    result = await UpdateBlogPostUseCase(post_repo, category_repo).execute(
        UpdateBlogPostCommand(uuid=post.uuid or "", actor_id=AUTHOR, title="Counselling Guide")
    )
    assert result.post.title == "Counselling Guide"
    assert result.post.slug == "admission-guide"


@pytest.mark.asyncio
async def test_a_deleted_post_disappears_from_the_public_feed(post_repo, category_repo, public_repo) -> None:
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)

    await DeleteBlogPostUseCase(post_repo).execute(DeleteBlogPostCommand(uuid=post.uuid or "", actor_id=AUTHOR))

    assert (await ListPublishedPostsUseCase(public_repo).execute(ListPublishedPostsQuery())).page.items == []
    # Soft, not hard: the row stays so the slug cannot be immediately reclaimed.
    assert post_repo.store[post.id].deleted_at is not None


@pytest.mark.asyncio
async def test_reading_a_post_counts_a_view(post_repo, category_repo, public_repo) -> None:
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)
    use_case = GetPublishedPostUseCase(public_repo, post_repo)

    await use_case.execute(GetPublishedPostBySlugQuery(slug="admission-guide"))
    await use_case.execute(GetPublishedPostBySlugQuery(slug="admission-guide"))

    assert post_repo.store[post.id].view_count == 2


@pytest.mark.asyncio
async def test_an_edit_does_not_clobber_the_view_count(post_repo, category_repo, public_repo) -> None:
    """The entity a handler holds carries a stale count; writing it back would
    undo every view counted since it was read."""
    post = await _create(post_repo, category_repo)
    await _publish(post_repo, post)
    stale = await post_repo.get_by_uuid(post.uuid or "")
    await post_repo.increment_view_count(post.id)

    assert stale is not None
    await post_repo.update(stale)
    assert post_repo.store[post.id].view_count == 1


@pytest.mark.asyncio
async def test_a_post_carries_the_categories_it_was_given(post_repo, category_repo) -> None:
    category = (
        await CreateBlogCategoryUseCase(category_repo).execute(CreateBlogCategoryCommand(name="Admissions"))
    ).category

    post = await _create(post_repo, category_repo, category_uuids=[category.uuid or ""])
    assert post.category_ids == [category.id]
