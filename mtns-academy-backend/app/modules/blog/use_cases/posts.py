"""Blog post write side.

Authorship is enforced here, not in the router: `blog:update` is a global
permission, so a contributor holding it could otherwise edit anyone's post. An
actor may touch a post if they wrote it, or if they hold the editor permission
(`blog:moderate`), which the router resolves into `actor_is_editor`.
"""

from app.core.pagination import Page
from app.core.slugify import unique_slug
from app.modules.blog.cqrs.command import (
    UNSET,
    CreateBlogPostCommand,
    DeleteBlogPostCommand,
    PublishBlogPostCommand,
    UnpublishBlogPostCommand,
    UpdateBlogPostCommand,
)
from app.modules.blog.cqrs.query import GetBlogPostByUuidQuery, ListBlogPostsQuery
from app.modules.blog.cqrs.result import BlogPostResult, ListBlogPostsResult
from app.modules.blog.domain.entities import BlogPost
from app.modules.blog.domain.exceptions import BlogCategoryNotFoundError, BlogPostNotFoundError, NotPostAuthorError
from app.modules.blog.domain.interfaces import IBlogCategoryRepository, IBlogPostRepository


async def _resolve_category_ids(repo: IBlogCategoryRepository, uuids: list[str]) -> list[int]:
    ids: list[int] = []
    for uuid in uuids:
        category = await repo.get_by_uuid(uuid)
        if category is None or category.id is None:
            raise BlogCategoryNotFoundError(f"Category '{uuid}' not found.")
        ids.append(category.id)
    return ids


def _require_can_edit(post: BlogPost, actor_id: int, actor_is_editor: bool) -> None:
    if actor_is_editor or post.author_id == actor_id:
        return
    raise NotPostAuthorError("You can only change posts you wrote.")


class CreateBlogPostUseCase:
    def __init__(self, post_repo: IBlogPostRepository, category_repo: IBlogCategoryRepository) -> None:
        self.post_repo = post_repo
        self.category_repo = category_repo

    async def execute(self, command: CreateBlogPostCommand) -> BlogPostResult:
        category_ids = await _resolve_category_ids(self.category_repo, command.category_uuids)
        post = BlogPost(
            title=command.title,
            content=command.content,
            # Suffixed rather than rejected: two posts may legitimately share a
            # title across years ("2026 Admission Guide").
            slug=await unique_slug(command.title, self.post_repo.slug_taken),
            excerpt=command.excerpt,
            cover_image_url=command.cover_image_url,
            author_id=command.author_id,
            category_ids=category_ids,
            meta_title=command.meta_title,
            meta_description=command.meta_description,
        )
        return BlogPostResult(post=await self.post_repo.create(post))


class UpdateBlogPostUseCase:
    def __init__(self, post_repo: IBlogPostRepository, category_repo: IBlogCategoryRepository) -> None:
        self.post_repo = post_repo
        self.category_repo = category_repo

    async def execute(self, command: UpdateBlogPostCommand) -> BlogPostResult:
        post = await self.post_repo.get_by_uuid(command.uuid)
        if post is None:
            raise BlogPostNotFoundError(f"Post '{command.uuid}' not found.")
        _require_can_edit(post, command.actor_id, command.actor_is_editor)

        if command.title is not None and command.title != post.title:
            post.title = command.title
            # The slug of a published post is a live URL. Renaming the title of
            # a draft is free; renaming a published post would break inbound
            # links, so its slug is left alone.
            if post.published_at is None:
                post.slug = await unique_slug(
                    command.title, lambda slug: self.post_repo.slug_taken(slug, excluding_id=post.id)
                )

        if command.content is not None:
            post.content = command.content
        if command.excerpt is not None:
            post.excerpt = command.excerpt or None
        if command.cover_image_url is not None:
            post.cover_image_url = command.cover_image_url or None
        if command.category_uuids is not None:
            post.category_ids = await _resolve_category_ids(self.category_repo, command.category_uuids)
        if command.meta_title != UNSET:
            post.meta_title = command.meta_title or None  # type: ignore[assignment]
        if command.meta_description != UNSET:
            post.meta_description = command.meta_description or None  # type: ignore[assignment]

        return BlogPostResult(post=await self.post_repo.update(post))


class PublishBlogPostUseCase:
    def __init__(self, repo: IBlogPostRepository) -> None:
        self.repo = repo

    async def execute(self, command: PublishBlogPostCommand) -> BlogPostResult:
        post = await self.repo.get_by_uuid(command.uuid)
        if post is None:
            raise BlogPostNotFoundError(f"Post '{command.uuid}' not found.")
        _require_can_edit(post, command.actor_id, command.actor_is_editor)

        if command.scheduled_for is not None:
            post.schedule(command.scheduled_for)
        else:
            post.publish()
        return BlogPostResult(post=await self.repo.update(post))


class UnpublishBlogPostUseCase:
    def __init__(self, repo: IBlogPostRepository) -> None:
        self.repo = repo

    async def execute(self, command: UnpublishBlogPostCommand) -> BlogPostResult:
        post = await self.repo.get_by_uuid(command.uuid)
        if post is None:
            raise BlogPostNotFoundError(f"Post '{command.uuid}' not found.")
        _require_can_edit(post, command.actor_id, command.actor_is_editor)

        post.unpublish()
        return BlogPostResult(post=await self.repo.update(post))


class DeleteBlogPostUseCase:
    def __init__(self, repo: IBlogPostRepository) -> None:
        self.repo = repo

    async def execute(self, command: DeleteBlogPostCommand) -> BlogPostResult:
        post = await self.repo.get_by_uuid(command.uuid)
        if post is None:
            raise BlogPostNotFoundError(f"Post '{command.uuid}' not found.")
        _require_can_edit(post, command.actor_id, command.actor_is_editor)

        await self.repo.soft_delete(command.uuid)
        return BlogPostResult(post=post)


class GetBlogPostUseCase:
    def __init__(self, repo: IBlogPostRepository) -> None:
        self.repo = repo

    async def by_uuid(self, query: GetBlogPostByUuidQuery) -> BlogPost:
        post = await self.repo.get_by_uuid(query.uuid)
        if post is None or post.deleted_at is not None:
            raise BlogPostNotFoundError(f"Post '{query.uuid}' not found.")
        return post


class ListBlogPostsUseCase:
    def __init__(self, post_repo: IBlogPostRepository, category_repo: IBlogCategoryRepository) -> None:
        self.post_repo = post_repo
        self.category_repo = category_repo

    async def execute(self, query: ListBlogPostsQuery, author_id: int | None = None) -> ListBlogPostsResult:
        category_id = None
        if query.category_uuid is not None:
            category = await self.category_repo.get_by_uuid(query.category_uuid)
            if category is None:
                raise BlogCategoryNotFoundError(f"Category '{query.category_uuid}' not found.")
            category_id = category.id

        items, total = await self.post_repo.list_all(
            status=query.status,
            author_id=author_id,
            category_id=category_id,
            search=query.search,
            pagination=query.pagination,
        )
        page: Page[BlogPost] = Page(
            items=items, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListBlogPostsResult(page=page)
