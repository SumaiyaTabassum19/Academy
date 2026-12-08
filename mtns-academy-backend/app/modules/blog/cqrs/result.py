from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.blog.domain.entities import BlogCategory, BlogPost


@dataclass(frozen=True)
class BlogCategoryResult:
    category: BlogCategory


@dataclass(frozen=True)
class ListBlogCategoriesResult:
    page: Page[BlogCategory]


@dataclass(frozen=True)
class BlogPostResult:
    post: BlogPost


@dataclass(frozen=True)
class ListBlogPostsResult:
    page: Page[BlogPost]
