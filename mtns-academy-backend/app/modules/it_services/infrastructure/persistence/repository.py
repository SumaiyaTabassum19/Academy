import uuid as uuid_lib

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.it_services.domain.entities import ITServiceRequest
from app.modules.it_services.domain.interfaces import IITServiceRequestRepository
from app.modules.it_services.infrastructure.persistence.mapper import (
    map_request_to_domain,
    map_request_to_persistence,
)
from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
)


class SQLAlchemyITServiceRequestRepository(IITServiceRequestRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, request: ITServiceRequest) -> ITServiceRequest:
        orm = map_request_to_persistence(request)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_request_to_domain(orm)

    async def get_by_uuid(self, uuid: str) -> ITServiceRequest | None:
        stmt = select(ITServiceRequestModel).where(
            ITServiceRequestModel.uuid == uuid_lib.UUID(uuid),
            ITServiceRequestModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_request_to_domain(orm) if orm else None

    async def update(self, request: ITServiceRequest) -> ITServiceRequest:
        orm = map_request_to_persistence(request)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_request_to_domain(merged)

    async def list_requests(
        self,
        status: str | None = None,
        service_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[ITServiceRequest], int]:
        base = select(ITServiceRequestModel).where(
            ITServiceRequestModel.deleted_at.is_(None)
        )

        if status:
            base = base.where(ITServiceRequestModel.status == status)
        if service_slug:
            base = base.where(ITServiceRequestModel.service_slug == service_slug)
        if search:
            pattern = f"%{search.strip()}%"
            base = base.where(
                or_(
                    ITServiceRequestModel.name.ilike(pattern),
                    ITServiceRequestModel.email.ilike(pattern),
                    ITServiceRequestModel.project_title.ilike(pattern),
                )
            )

        count_stmt = select(func.count()).select_from(base.subquery())
        total = int((await self.session.execute(count_stmt)).scalar_one())

        stmt = (
            base.order_by(ITServiceRequestModel.created_at.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_request_to_domain(row) for row in rows], total
