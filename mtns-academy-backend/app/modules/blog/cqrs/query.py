from dataclasses import dataclass, field

from app.core.pagination import PaginationParams
from app.modules.blog.domain.entities import BlogPostStatus


@dataclass(frozen=True)
class GetBlogPostByUuidQuery:
    uuid: str


@dataclass(frozen=True)
class ListBlogPostsQuery:
    status: BlogPostStatus | None = None
    author_uuid: str | None = None
    category_uuid: str | None = None
    search: str | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)


@dataclass(frozen=True)
class GetPublishedPostBySlugQuery:
    slug: str
    count_view: bool = True


@dataclass(frozen=True)
class ListPublishedPostsQuery:
    category_slug: str | None = None
    search: str | None = None
    pagination: PaginationParams = field(default_factory=PaginationParams)


@dataclass(frozen=True)
class ListBlogCategoriesQuery:
    roots_only: bool = False
    pagination: PaginationParams = field(default_factory=PaginationParams)
