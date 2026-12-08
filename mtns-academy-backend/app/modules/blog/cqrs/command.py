from dataclasses import dataclass, field
from datetime import datetime

# `None` means "make this a root" / "clear this field", so a separate sentinel
# is needed for "leave it alone".
UNSET = "UNSET"


@dataclass(frozen=True)
class CreateBlogCategoryCommand:
    name: str
    description: str | None = None
    parent_uuid: str | None = None


@dataclass(frozen=True)
class UpdateBlogCategoryCommand:
    uuid: str
    name: str | None = None
    description: str | None = None
    parent_uuid: str | None | object = UNSET


@dataclass(frozen=True)
class DeleteBlogCategoryCommand:
    uuid: str


@dataclass(frozen=True)
class CreateBlogPostCommand:
    title: str
    content: str
    author_id: int
    excerpt: str | None = None
    cover_image_url: str | None = None
    category_uuids: list[str] = field(default_factory=list)
    meta_title: str | None = None
    meta_description: str | None = None


@dataclass(frozen=True)
class UpdateBlogPostCommand:
    uuid: str
    actor_id: int
    actor_is_editor: bool = False
    title: str | None = None
    content: str | None = None
    excerpt: str | None = None
    cover_image_url: str | None = None
    category_uuids: list[str] | None = None
    meta_title: str | None | object = UNSET
    meta_description: str | None | object = UNSET


@dataclass(frozen=True)
class PublishBlogPostCommand:
    uuid: str
    actor_id: int
    actor_is_editor: bool = False
    scheduled_for: datetime | None = None


@dataclass(frozen=True)
class UnpublishBlogPostCommand:
    uuid: str
    actor_id: int
    actor_is_editor: bool = False


@dataclass(frozen=True)
class DeleteBlogPostCommand:
    uuid: str
    actor_id: int
    actor_is_editor: bool = False
