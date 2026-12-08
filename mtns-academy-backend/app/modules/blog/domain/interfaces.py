from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.blog.domain.entities import BlogCategory, BlogPost, BlogPostStatus


class IBlogCategoryRepository(ABC):
    @abstractmethod
    async def get_by_id(self, category_id: int) -> BlogCategory | None:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> BlogCategory | None:
        pass

    @abstractmethod
    async def get_by_slug(self, slug: str) -> BlogCategory | None:
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> BlogCategory | None:
        pass

    @abstractmethod
    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        pass

    @abstractmethod
    async def ancestor_ids(self, category_id: int) -> tuple[int, ...]:
        pass

    @abstractmethod
    async def child_count(self, category_id: int) -> int:
        pass

    @abstractmethod
    async def create(self, category: BlogCategory) -> BlogCategory:
        pass

    @abstractmethod
    async def update(self, category: BlogCategory) -> BlogCategory:
        pass

    @abstractmethod
    async def delete(self, uuid: str) -> None:
        pass

    @abstractmethod
    async def list_all(
        self, roots_only: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[BlogCategory], int]:
        pass


class IBlogPostRepository(ABC):
    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> BlogPost | None:
        pass

    @abstractmethod
    async def get_by_slug(self, slug: str) -> BlogPost | None:
        pass

    @abstractmethod
    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        pass

    @abstractmethod
    async def create(self, post: BlogPost) -> BlogPost:
        pass

    @abstractmethod
    async def update(self, post: BlogPost) -> BlogPost:
        pass

    @abstractmethod
    async def soft_delete(self, uuid: str) -> None:
        pass

    @abstractmethod
    async def increment_view_count(self, post_id: int) -> None:
        """Bump the counter without reading the row first.

        A plain read-modify-write loses concurrent views; this must be a single
        UPDATE … SET view_count = view_count + 1.
        """

    @abstractmethod
    async def list_all(
        self,
        status: BlogPostStatus | None = None,
        author_id: int | None = None,
        category_id: int | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[BlogPost], int]:
        """Admin listing. Includes drafts; excludes soft-deleted rows."""


class IPublicBlogPostRepository(ABC):
    """The read side for anonymous callers.

    A separate port, not a flag on `IBlogPostRepository`, because a boolean a
    caller can flip is one wrong argument away from serving drafts. This
    implementation cannot return an unpublished post at all.
    """

    @abstractmethod
    async def get_published_by_slug(self, slug: str) -> BlogPost | None:
        pass

    @abstractmethod
    async def list_published(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[BlogPost], int]:
        pass
