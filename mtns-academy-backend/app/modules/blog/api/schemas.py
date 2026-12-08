from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.blog.domain.entities import BlogCategory, BlogPost


class CreateBlogCategoryRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    parent_uuid: str | None = Field(default=None, description="Parent category, for a subcategory.")


class UpdateBlogCategoryRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    parent_uuid: str | None | object = Field(
        default="UNSET", description="Send null to make this a root; omit to leave the parent alone."
    )


class BlogCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    name: str
    slug: str
    description: str | None
    parent_id: int | None
    created_at: datetime | None

    @classmethod
    def from_entity(cls, category: BlogCategory) -> BlogCategoryResponse:
        return cls(
            uuid=category.uuid or "",
            name=category.name,
            slug=category.slug,
            description=category.description,
            parent_id=category.parent_id,
            created_at=category.created_at,
        )


BlogCategoryListResponse = PaginatedResponse[BlogCategoryResponse]


class CreateBlogPostRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1)
    excerpt: str | None = Field(default=None, max_length=500)
    cover_image_url: str | None = Field(default=None, max_length=500)
    category_uuids: list[str] = Field(default_factory=list)
    meta_title: str | None = Field(default=None, max_length=200)
    meta_description: str | None = Field(default=None, max_length=500)


class UpdateBlogPostRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    content: str | None = Field(default=None, min_length=1)
    excerpt: str | None = Field(default=None, max_length=500)
    cover_image_url: str | None = Field(default=None, max_length=500)
    category_uuids: list[str] | None = None
    meta_title: str | None | object = "UNSET"
    meta_description: str | None | object = "UNSET"


class PublishBlogPostRequest(BaseModel):
    scheduled_for: datetime | None = Field(
        default=None, description="Publish at this time instead of now. Omit to publish immediately."
    )


class BlogPostResponse(BaseModel):
    """The admin view. Carries the draft body and the author's internal id."""

    model_config = ConfigDict(from_attributes=True)

    uuid: str
    title: str
    slug: str
    excerpt: str | None
    content: str
    cover_image_url: str | None
    author_id: int | None
    status: str
    published_at: datetime | None
    view_count: int
    category_names: list[str]
    meta_title: str | None
    meta_description: str | None
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, post: BlogPost) -> BlogPostResponse:
        return cls(
            uuid=post.uuid or "",
            title=post.title,
            slug=post.slug,
            excerpt=post.excerpt,
            content=post.content,
            cover_image_url=post.cover_image_url,
            author_id=post.author_id,
            status=post.status.value,
            published_at=post.published_at,
            view_count=post.view_count,
            category_names=post.category_names,
            meta_title=post.meta_title,
            meta_description=post.meta_description,
            created_at=post.created_at,
            updated_at=post.updated_at,
        )


BlogPostListResponse = PaginatedResponse[BlogPostResponse]


class PublicBlogPostResponse(BaseModel):
    """The anonymous view.

    A separate schema, not the admin one with fields hidden: `author_id`,
    `status` and `updated_at` are simply not on it, so a future field added to
    the admin response cannot leak here by default.
    """

    uuid: str
    title: str
    slug: str
    excerpt: str | None
    content: str
    cover_image_url: str | None
    published_at: datetime | None
    view_count: int
    categories: list[str]
    meta_title: str | None
    meta_description: str | None

    @classmethod
    def from_entity(cls, post: BlogPost) -> PublicBlogPostResponse:
        return cls(
            uuid=post.uuid or "",
            title=post.title,
            slug=post.slug,
            excerpt=post.excerpt,
            content=post.content,
            cover_image_url=post.cover_image_url,
            published_at=post.published_at,
            view_count=post.view_count,
            categories=post.category_names,
            meta_title=post.meta_title,
            meta_description=post.meta_description,
        )


class PublicBlogPostSummary(BaseModel):
    """The feed row. Carries no `content` at all — a list of twenty posts must
    not ship twenty article bodies."""

    uuid: str
    title: str
    slug: str
    excerpt: str | None
    cover_image_url: str | None
    published_at: datetime | None
    categories: list[str]

    @classmethod
    def from_entity(cls, post: BlogPost) -> PublicBlogPostSummary:
        return cls(
            uuid=post.uuid or "",
            title=post.title,
            slug=post.slug,
            excerpt=post.excerpt,
            cover_image_url=post.cover_image_url,
            published_at=post.published_at,
            categories=post.category_names,
        )


PublicBlogPostListResponse = PaginatedResponse[PublicBlogPostSummary]
