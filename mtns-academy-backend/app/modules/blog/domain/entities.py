"""Blog posts and their taxonomy.

`blog_categories` is a separate table from `course_categories` rather than one
shared table discriminated by `type`. Sharing would couple two contexts this
codebase slices vertically, and the two taxonomies diverge quickly — a course
category is a service line a student buys into, a blog category is a subject
someone browses. The cost is a little duplication in the tree logic; the benefit
is that neither table's constraints have to accommodate the other's shape.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from app.modules.blog.domain.exceptions import (
    BlogCategoryCycleError,
    BlogPostAlreadyPublishedError,
    BlogPostNotPublishedError,
)


class BlogPostStatus(StrEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    ARCHIVED = "archived"


@dataclass
class BlogCategory:
    name: str
    slug: str = ""
    description: str | None = None
    parent_id: int | None = None
    id: int | None = None
    uuid: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def reparent(self, parent_id: int | None, ancestor_ids: tuple[int, ...] = ()) -> None:
        if parent_id is not None and parent_id == self.id:
            raise BlogCategoryCycleError("A category cannot be its own parent.")
        if self.id is not None and self.id in ancestor_ids:
            raise BlogCategoryCycleError("That would put the category inside its own subtree.")
        self.parent_id = parent_id


@dataclass
class BlogPost:
    title: str
    content: str
    slug: str = ""
    excerpt: str | None = None
    cover_image_url: str | None = None
    author_id: int | None = None
    status: BlogPostStatus = BlogPostStatus.DRAFT
    published_at: datetime | None = None
    view_count: int = 0
    category_ids: list[int] = field(default_factory=list)
    category_names: list[str] = field(default_factory=list)
    meta_title: str | None = None
    meta_description: str | None = None
    id: int | None = None
    uuid: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def publish(self, at: datetime | None = None) -> None:
        if self.status is BlogPostStatus.PUBLISHED:
            raise BlogPostAlreadyPublishedError("This post is already published.")
        self.status = BlogPostStatus.PUBLISHED
        self.published_at = at or self.published_at or datetime.now(UTC)

    def schedule(self, at: datetime) -> None:
        if self.status is BlogPostStatus.PUBLISHED:
            raise BlogPostAlreadyPublishedError("Unpublish the post before scheduling it.")
        self.status = BlogPostStatus.SCHEDULED
        self.published_at = at

    def unpublish(self) -> None:
        """Back to draft. `published_at` is kept, so re-publishing does not
        silently move the post to the top of the feed."""
        if self.status is not BlogPostStatus.PUBLISHED:
            raise BlogPostNotPublishedError("This post is not published.")
        self.status = BlogPostStatus.DRAFT

    def archive(self) -> None:
        self.status = BlogPostStatus.ARCHIVED

    def is_visible_to_public(self, now: datetime | None = None) -> bool:
        """Published, not deleted, and its publish time has actually arrived.

        A scheduled post is only visible once the clock passes `published_at` --
        the read query must apply the same rule, or scheduling leaks the post.
        """
        if self.deleted_at is not None:
            return False
        if self.status is not BlogPostStatus.PUBLISHED:
            return False
        if self.published_at is None:
            return True
        return self.published_at <= (now or datetime.now(UTC))

    def update_meta(self, meta_title: str | None, meta_description: str | None) -> None:
        self.meta_title = meta_title
        self.meta_description = meta_description
