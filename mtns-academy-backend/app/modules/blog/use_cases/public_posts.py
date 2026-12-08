"""The anonymous read side.

Two separate use cases from the admin ones, over a separate repository port,
rather than a `published_only=True` argument. A flag is one wrong call away from
serving a draft to the internet; a port that has no way to express "include
drafts" cannot leak one however it is called.
"""

from app.core.pagination import Page
from app.modules.blog.cqrs.query import GetPublishedPostBySlugQuery, ListPublishedPostsQuery
from app.modules.blog.cqrs.result import ListBlogPostsResult
from app.modules.blog.domain.entities import BlogPost
from app.modules.blog.domain.exceptions import BlogPostNotFoundError
from app.modules.blog.domain.interfaces import IBlogPostRepository, IPublicBlogPostRepository


class GetPublishedPostUseCase:
    def __init__(self, repo: IPublicBlogPostRepository, write_repo: IBlogPostRepository | None = None) -> None:
        self.repo = repo
        self.write_repo = write_repo

    async def execute(self, query: GetPublishedPostBySlugQuery) -> BlogPost:
        post = await self.repo.get_published_by_slug(query.slug)
        if post is None:
            raise BlogPostNotFoundError(f"Post '{query.slug}' not found.")

        if query.count_view and self.write_repo is not None and post.id is not None:
            # An in-database increment, not a read-modify-write: two concurrent
            # readers must both be counted.
            await self.write_repo.increment_view_count(post.id)
            post.view_count += 1

        return post


class ListPublishedPostsUseCase:
    def __init__(self, repo: IPublicBlogPostRepository) -> None:
        self.repo = repo

    async def execute(self, query: ListPublishedPostsQuery) -> ListBlogPostsResult:
        items, total = await self.repo.list_published(
            category_slug=query.category_slug, search=query.search, pagination=query.pagination
        )
        page: Page[BlogPost] = Page(
            items=items, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListBlogPostsResult(page=page)
