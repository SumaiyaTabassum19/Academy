from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.course_category.domain.entities import CourseCategory, CourseCategoryType
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository
from app.modules.course_category.infrastructure.persistence.mapper import map_to_domain, map_to_persistence
from app.modules.course_category.infrastructure.persistence.models import CourseCategoryModel


class SQLAlchemyCourseCategoryRepository(ICourseCategoryRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, category_id: int) -> CourseCategory | None:
        orm = await self.session.get(CourseCategoryModel, category_id)
        return map_to_domain(orm) if orm else None

    async def get_by_uuid(self, uuid: str) -> CourseCategory | None:
        stmt = select(CourseCategoryModel).where(CourseCategoryModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def get_by_name(self, name: str) -> CourseCategory | None:
        stmt = select(CourseCategoryModel).where(CourseCategoryModel.name == name)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def create(self, category: CourseCategory) -> CourseCategory:
        orm = map_to_persistence(category)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_to_domain(orm)

    async def update(self, category: CourseCategory) -> CourseCategory:
        orm = map_to_persistence(category)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_to_domain(merged)

    async def delete(self, uuid: str) -> None:
        category = await self.get_by_uuid(uuid)
        if category and category.id:
            orm = await self.session.get(CourseCategoryModel, category.id)
            if orm:
                await self.session.delete(orm)
                await self.session.flush()

    async def get_by_slug(self, slug: str) -> CourseCategory | None:
        result = await self.session.execute(select(CourseCategoryModel).where(CourseCategoryModel.slug == slug))
        orm = result.scalar_one_or_none()
        return map_to_domain(orm) if orm else None

    async def slug_taken(self, slug: str, excluding_id: int | None = None) -> bool:
        stmt = select(CourseCategoryModel.id).where(CourseCategoryModel.slug == slug)
        if excluding_id is not None:
            stmt = stmt.where(CourseCategoryModel.id != excluding_id)
        result = await self.session.execute(stmt.limit(1))
        return result.scalar_one_or_none() is not None

    async def ancestor_ids(self, category_id: int) -> tuple[int, ...]:
        # Walked in Python rather than with a recursive CTE: the tree is two or
        # three deep and read once per reparent, and the loop is bounded so a
        # cycle already in the data cannot hang the request.
        ancestors: list[int] = []
        seen = {category_id}
        current = await self.session.get(CourseCategoryModel, category_id)
        while current is not None and current.parent_id is not None and current.parent_id not in seen:
            ancestors.append(current.parent_id)
            seen.add(current.parent_id)
            current = await self.session.get(CourseCategoryModel, current.parent_id)
        return tuple(ancestors)

    async def child_count(self, category_id: int) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(CourseCategoryModel).where(CourseCategoryModel.parent_id == category_id)
        )
        return result.scalar_one()

    async def list_all(
        self,
        type: CourseCategoryType | None = None,
        parent_id: int | None = None,
        roots_only: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseCategory], int]:
        base = select(CourseCategoryModel)
        if type is not None:
            base = base.where(CourseCategoryModel.type == type.value)
        if roots_only:
            base = base.where(CourseCategoryModel.parent_id.is_(None))
        elif parent_id is not None:
            base = base.where(CourseCategoryModel.parent_id == parent_id)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = base.order_by(CourseCategoryModel.name).offset(pagination.offset).limit(pagination.limit)
        result = await self.session.execute(stmt)
        orm_list = result.scalars().all()

        return [map_to_domain(c) for c in orm_list], total
