from dataclasses import replace
from datetime import UTC, datetime

import pytest
import uuid_utils

from app.core.pagination import PaginationParams
from app.modules.blog.domain.entities import BlogCategory, BlogPost, BlogPostStatus
from app.modules.blog.domain.interfaces import IBlogCategoryRepository, IBlogPostRepository, IPublicBlogPostRepository


class InMemoryBlogCategoryRepository(IBlogCategoryRepository):
    def __init__(self) -> None:
        self.store: dict[int, BlogCategory] = {}
        self._next_id = 1

    def _find(self, predicate) -> BlogCategory | None:
        return next((c for c in self.store.values() if predicate(c)), None)

    async def get_by_id(self, category_id: int) -> BlogCategory | None:
        return self.store.get(category_id)

    async def get_by_uuid(self, uuid: str) -> BlogCategory | None:
        return self._find(lambda c: c.uuid == uuid)

    async def get_by_slug(self, slug: str) -> BlogCategory | None:
        return self._find(lambda c: c.slug == slug)

    async def get_by_name(self, name: str) -> BlogCategory | None:
        return self._find(lambda c: c.name == name)

    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        return any(c.slug == slug and c.id != excluding_id for c in self.store.values())

    async def ancestor_ids(self, category_id: int) -> tuple[int, ...]:
        ancestors: list[int] = []
        seen = {category_id}
        current = self.store.get(category_id)
        while current is not None and current.parent_id is not None and current.parent_id not in seen:
            ancestors.append(current.parent_id)
            seen.add(current.parent_id)
            current = self.store.get(current.parent_id)
        return tuple(ancestors)

    async def child_count(self, category_id: int) -> int:
        return sum(1 for c in self.store.values() if c.parent_id == category_id)

    async def create(self, category: BlogCategory) -> BlogCategory:
        category.id = self._next_id
        self._next_id += 1
        category.uuid = str(uuid_utils.uuid7())
        category.created_at = datetime.now(UTC)
        self.store[category.id] = category
        return category

    async def update(self, category: BlogCategory) -> BlogCategory:
        assert category.id is not None
        self.store[category.id] = category
        return category

    async def delete(self, uuid: str) -> None:
        found = self._find(lambda c: c.uuid == uuid)
        if found and found.id:
            self.store.pop(found.id, None)

    async def list_all(
        self, roots_only: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[BlogCategory], int]:
        items = sorted(self.store.values(), key=lambda c: c.name)
        if roots_only:
            items = [c for c in items if c.parent_id is None]
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)


class InMemoryBlogPostRepository(IBlogPostRepository):
    def __init__(self) -> None:
        self.store: dict[int, BlogPost] = {}
        self._next_id = 1

    def _find(self, predicate) -> BlogPost | None:
        return next((p for p in self.store.values() if predicate(p)), None)

    async def get_by_uuid(self, uuid: str) -> BlogPost | None:
        return self._find(lambda p: p.uuid == uuid)

    async def get_by_slug(self, slug: str) -> BlogPost | None:
        return self._find(lambda p: p.slug == slug)

    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        return any(p.slug == slug and p.id != excluding_id for p in self.store.values())

    async def create(self, post: BlogPost) -> BlogPost:
        post.id = self._next_id
        self._next_id += 1
        post.uuid = str(uuid_utils.uuid7())
        post.created_at = datetime.now(UTC)
        self.store[post.id] = post
        return post

    async def update(self, post: BlogPost) -> BlogPost:
        assert post.id is not None
        self.store[post.id] = post
        return post

    async def soft_delete(self, uuid: str) -> None:
        found = self._find(lambda p: p.uuid == uuid)
        if found:
            found.deleted_at = datetime.now(UTC)

    async def increment_view_count(self, post_id: int) -> None:
        post = self.store.get(post_id)
        if post:
            post.view_count += 1

    async def list_all(
        self,
        status: BlogPostStatus | None = None,
        author_id: int | None = None,
        category_id: int | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[BlogPost], int]:
        items = [p for p in self.store.values() if p.deleted_at is None]
        if status is not None:
            items = [p for p in items if p.status is status]
        if author_id is not None:
            items = [p for p in items if p.author_id == author_id]
        if category_id is not None:
            items = [p for p in items if category_id in p.category_ids]
        if search:
            term = search.lower()
            items = [p for p in items if term in p.title.lower() or term in (p.excerpt or "").lower()]
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)


class InMemoryPublicBlogPostRepository(IPublicBlogPostRepository):
    """Backed by the same dict, filtered the way the SQL repository is.

    Reads return a *copy*, because the real repository maps a fresh entity out
    of the ORM row. Handing back the stored object instead would let a caller
    mutate the store by accident — and would hide exactly the aliasing bug the
    SQL path cannot have.
    """

    def __init__(self, backing: InMemoryBlogPostRepository) -> None:
        self.backing = backing

    def _visible(self) -> list[BlogPost]:
        return [replace(p) for p in self.backing.store.values() if p.is_visible_to_public()]

    async def get_published_by_slug(self, slug: str) -> BlogPost | None:
        return next((p for p in self._visible() if p.slug == slug), None)

    async def list_published(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[BlogPost], int]:
        items = self._visible()
        if search:
            term = search.lower()
            items = [p for p in items if term in p.title.lower() or term in (p.excerpt or "").lower()]
        items.sort(key=lambda p: p.published_at or datetime.min.replace(tzinfo=UTC), reverse=True)
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)


@pytest.fixture
def category_repo() -> InMemoryBlogCategoryRepository:
    return InMemoryBlogCategoryRepository()


@pytest.fixture
def post_repo() -> InMemoryBlogPostRepository:
    return InMemoryBlogPostRepository()


@pytest.fixture
def public_repo(post_repo) -> InMemoryPublicBlogPostRepository:
    return InMemoryPublicBlogPostRepository(post_repo)
