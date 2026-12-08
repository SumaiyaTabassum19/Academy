from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.session.domain.entities import RevocationReason, UserSession
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.session.infrastructure.persistence.mapper import map_session_to_domain, map_session_to_persistence
from app.modules.session.infrastructure.persistence.models import UserSessionModel


class SQLAlchemySessionRepository(ISessionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, user_session: UserSession) -> UserSession:
        orm = map_session_to_persistence(user_session)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_session_to_domain(orm)

    async def get_by_uuid(self, uuid: str) -> UserSession | None:
        stmt = select(UserSessionModel).where(UserSessionModel.uuid == uuid)
        result = await self.session.execute(stmt)
        orm = result.scalar_one_or_none()
        return map_session_to_domain(orm) if orm else None

    async def get_by_refresh_jti(self, jti: str) -> UserSession | None:
        stmt = select(UserSessionModel).where(
            or_(UserSessionModel.refresh_jti == jti, UserSessionModel.previous_refresh_jti == jti)
        )
        result = await self.session.execute(stmt)
        orm = result.scalars().first()
        return map_session_to_domain(orm) if orm else None

    async def update(self, user_session: UserSession) -> UserSession:
        orm = map_session_to_persistence(user_session)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_session_to_domain(merged)

    def _active_filter(self, stmt, now: datetime):  # type: ignore[no-untyped-def]
        return stmt.where(UserSessionModel.revoked_at.is_(None), UserSessionModel.expires_at > now)

    async def list_for_user(
        self, user_id: int, include_revoked: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[UserSession], int]:
        base = select(UserSessionModel).where(UserSessionModel.user_id == user_id)
        if not include_revoked:
            base = self._active_filter(base, datetime.now(UTC))

        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = base.order_by(UserSessionModel.last_active_at.desc()).offset(pagination.offset).limit(pagination.limit)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_session_to_domain(r) for r in rows], total

    async def count_active_for_user(self, user_id: int) -> int:
        base = self._active_filter(
            select(UserSessionModel).where(UserSessionModel.user_id == user_id), datetime.now(UTC)
        )
        stmt = select(func.count()).select_from(base.subquery())
        return int((await self.session.execute(stmt)).scalar_one())

    async def revoke_all_for_user(
        self, user_id: int, reason: RevocationReason, except_uuid: str | None = None
    ) -> list[UserSession]:
        now = datetime.now(UTC)
        base = self._active_filter(select(UserSessionModel).where(UserSessionModel.user_id == user_id), now)
        if except_uuid is not None:
            base = base.where(UserSessionModel.uuid != except_uuid)

        rows = (await self.session.execute(base)).scalars().all()
        revoked: list[UserSession] = []
        for orm in rows:
            orm.revoked_at = now
            orm.revoked_reason = reason.value
            revoked.append(map_session_to_domain(orm))
        await self.session.flush()
        return revoked

    async def revoke_immediately(self, user_session: UserSession, reason: RevocationReason) -> UserSession:
        user_session.revoke(reason)
        orm = map_session_to_persistence(user_session)
        merged = await self.session.merge(orm)
        # The only repository method that commits, deliberately: the caller
        # raises immediately afterwards and would otherwise lose this write.
        await self.session.commit()
        await self.session.refresh(merged)
        return map_session_to_domain(merged)

    async def list_all(
        self,
        user_id: int | None = None,
        include_revoked: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[UserSession], int]:
        base = select(UserSessionModel)
        if user_id is not None:
            base = base.where(UserSessionModel.user_id == user_id)
        if not include_revoked:
            base = self._active_filter(base, datetime.now(UTC))

        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = base.order_by(UserSessionModel.last_active_at.desc()).offset(pagination.offset).limit(pagination.limit)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_session_to_domain(r) for r in rows], total
