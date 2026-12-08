from datetime import UTC, datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.core.pagination import PaginationParams
from app.modules.blog.domain.entities import BlogCategory, BlogPost, BlogPostStatus
from app.modules.blog.domain.interfaces import IBlogCategoryRepository, IBlogPostRepository, IPublicBlogPostRepository
from app.modules.blog.infrastructure.persistence.mapper import (
    map_category_to_domain,
    map_category_to_persistence,
    map_post_to_domain,
    map_post_to_persistence,
)
from app.modules.blog.infrastructure.persistence.models import BlogCategoryModel, BlogPostModel, blog_post_category_map


class SQLAlchemyBlogCategoryRepository(IBlogCategoryRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, category_id: int) -> BlogCategory | None:
        orm = await self.session.get(BlogCategoryModel, category_id)
        return map_category_to_domain(orm) if orm else None

    async def _one(self, stmt: Select[tuple[BlogCategoryModel]]) -> BlogCategory | None:
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_category_to_domain(orm) if orm else None

    async def get_by_uuid(self, uuid: str) -> BlogCategory | None:
        return await self._one(select(BlogCategoryModel).where(BlogCategoryModel.uuid == uuid))

    async def get_by_slug(self, slug: str) -> BlogCategory | None:
        return await self._one(select(BlogCategoryModel).where(BlogCategoryModel.slug == slug))

    async def get_by_name(self, name: str) -> BlogCategory | None:
        return await self._one(select(BlogCategoryModel).where(BlogCategoryModel.name == name))

    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        stmt = select(BlogCategoryModel.id).where(BlogCategoryModel.slug == slug)
        if excluding_id is not None:
            stmt = stmt.where(BlogCategoryModel.id != excluding_id)
        result = await self.session.execute(stmt.limit(1))
        return result.scalar_one_or_none() is not None

    async def ancestor_ids(self, category_id: int) -> tuple[int, ...]:
        ancestors: list[int] = []
        seen = {category_id}
        current = await self.session.get(BlogCategoryModel, category_id)
        while current is not None and current.parent_id is not None and current.parent_id not in seen:
            ancestors.append(current.parent_id)
            seen.add(current.parent_id)
            current = await self.session.get(BlogCategoryModel, current.parent_id)
        return tuple(ancestors)

    async def child_count(self, category_id: int) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(BlogCategoryModel).where(BlogCategoryModel.parent_id == category_id)
        )
        return result.scalar_one()

    async def create(self, category: BlogCategory) -> BlogCategory:
        orm = map_category_to_persistence(category)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_category_to_domain(orm)

    async def update(self, category: BlogCategory) -> BlogCategory:
        merged = await self.session.merge(map_category_to_persistence(category))
        await self.session.flush()
        await self.session.refresh(merged)
        return map_category_to_domain(merged)

    async def delete(self, uuid: str) -> None:
        result = await self.session.execute(select(BlogCategoryModel).where(BlogCategoryModel.uuid == uuid))
        orm = result.scalar_one_or_none()
        if orm:
            await self.session.delete(orm)
            await self.session.flush()

    async def list_all(
        self, roots_only: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[BlogCategory], int]:
        base = select(BlogCategoryModel)
        if roots_only:
            base = base.where(BlogCategoryModel.parent_id.is_(None))

        total = (await self.session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        stmt = base.order_by(BlogCategoryModel.name).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        return [map_category_to_domain(c) for c in result.scalars().all()], total


class SQLAlchemyBlogPostRepository(IBlogPostRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _orm_by_uuid(self, uuid: str) -> BlogPostModel | None:
        result = await self.session.execute(select(BlogPostModel).where(BlogPostModel.uuid == uuid))
        return result.unique().scalar_one_or_none()

    async def get_by_uuid(self, uuid: str) -> BlogPost | None:
        orm = await self._orm_by_uuid(uuid)
        return map_post_to_domain(orm) if orm else None

    async def get_by_slug(self, slug: str) -> BlogPost | None:
        result = await self.session.execute(select(BlogPostModel).where(BlogPostModel.slug == slug))
        orm = result.unique().scalar_one_or_none()
        return map_post_to_domain(orm) if orm else None

    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        stmt = select(BlogPostModel.id).where(BlogPostModel.slug == slug)
        if excluding_id is not None:
            stmt = stmt.where(BlogPostModel.id != excluding_id)
        result = await self.session.execute(stmt.limit(1))
        return result.scalar_one_or_none() is not None

    async def _sync_categories(self, orm: BlogPostModel, category_ids: list[int]) -> None:
        if not category_ids:
            orm.categories = []
            return
        result = await self.session.execute(select(BlogCategoryModel).where(BlogCategoryModel.id.in_(category_ids)))
        orm.categories = list(result.scalars().unique().all())

    async def create(self, post: BlogPost) -> BlogPost:
        orm = map_post_to_persistence(post)
        await self._sync_categories(orm, post.category_ids)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_post_to_domain(orm)

    async def update(self, post: BlogPost) -> BlogPost:
        assert post.id is not None
        orm = await self.session.get(BlogPostModel, post.id)
        if orm is None:
            return post

        orm.title = post.title
        orm.slug = post.slug
        orm.excerpt = post.excerpt
        orm.content = post.content
        orm.cover_image_url = post.cover_image_url
        orm.status = post.status.value
        orm.published_at = post.published_at
        orm.meta_title = post.meta_title
        orm.meta_description = post.meta_description
        orm.deleted_at = post.deleted_at
        # view_count is deliberately not written back: it is owned by
        # increment_view_count, and copying a stale entity value here would undo
        # every view counted since the entity was read.
        await self._sync_categories(orm, post.category_ids)

        await self.session.flush()
        await self.session.refresh(orm)
        return map_post_to_domain(orm)

    async def soft_delete(self, uuid: str) -> None:
        orm = await self._orm_by_uuid(uuid)
        if orm:
            orm.deleted_at = datetime.now(UTC)
            await self.session.flush()

    async def increment_view_count(self, post_id: int) -> None:
        await self.session.execute(
            update(BlogPostModel).where(BlogPostModel.id == post_id).values(view_count=BlogPostModel.view_count + 1)
        )

    async def list_all(
        self,
        status: BlogPostStatus | None = None,
        author_id: int | None = None,
        category_id: int | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[BlogPost], int]:
        base = select(BlogPostModel).where(BlogPostModel.deleted_at.is_(None))
        if status is not None:
            base = base.where(BlogPostModel.status == status.value)
        if author_id is not None:
            base = base.where(BlogPostModel.author_id == author_id)
        if category_id is not None:
            base = base.where(
                BlogPostModel.id.in_(
                    select(blog_post_category_map.c.post_id).where(blog_post_category_map.c.category_id == category_id)
                )
            )
        if search:
            term = f"%{search.lower()}%"
            base = base.where(
                or_(func.lower(BlogPostModel.title).like(term), func.lower(BlogPostModel.excerpt).like(term))
            )

        total = (await self.session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        stmt = base.order_by(BlogPostModel.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        return [map_post_to_domain(p) for p in result.unique().scalars().all()], total


class SQLAlchemyPublicBlogPostRepository(IPublicBlogPostRepository):
    """Hard-filtered to what an anonymous reader may see.

    The filters are applied in `_visible()` and every query starts from it, so
    there is no argument a caller can pass that returns a draft.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _visible(self) -> Select[tuple[BlogPostModel]]:
        return (
            select(BlogPostModel)
            .where(BlogPostModel.deleted_at.is_(None))
            .where(BlogPostModel.status == BlogPostStatus.PUBLISHED.value)
            # A scheduled-then-published post must not appear early.
            .where(or_(BlogPostModel.published_at.is_(None), BlogPostModel.published_at <= func.now()))
        )

    async def get_published_by_slug(self, slug: str) -> BlogPost | None:
        result = await self.session.execute(self._visible().where(BlogPostModel.slug == slug))
        orm = result.unique().scalar_one_or_none()
        return map_post_to_domain(orm) if orm else None

    async def list_published(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[BlogPost], int]:
        base = self._visible()
        if category_slug:
            base = base.where(
                BlogPostModel.id.in_(
                    select(blog_post_category_map.c.post_id)
                    .join(BlogCategoryModel, BlogCategoryModel.id == blog_post_category_map.c.category_id)
                    .where(BlogCategoryModel.slug == category_slug)
                )
            )
        if search:
            term = f"%{search.lower()}%"
            base = base.where(
                or_(func.lower(BlogPostModel.title).like(term), func.lower(BlogPostModel.excerpt).like(term))
            )

        total = (await self.session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        stmt = base.order_by(BlogPostModel.published_at.desc()).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        return [map_post_to_domain(p) for p in result.unique().scalars().all()], total
