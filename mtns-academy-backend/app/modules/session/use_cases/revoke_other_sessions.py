from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.modules.session.cqrs.command import RevokeOtherSessionsCommand
from app.modules.session.cqrs.result import RevokeOtherSessionsResult
from app.modules.session.domain.entities import RevocationReason
from app.modules.session.domain.events import SessionRevokedEvent
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.session.use_cases.revocation import write_revocation_markers


class RevokeOtherSessionsUseCase:
    def __init__(self, session_repo: ISessionRepository, cache: ICacheService, event_bus: IEventBus) -> None:
        self.session_repo = session_repo
        self.cache = cache
        self.event_bus = event_bus

    async def execute(self, command: RevokeOtherSessionsCommand) -> RevokeOtherSessionsResult:
        revoked = await self.session_repo.revoke_all_for_user(
            user_id=command.user_id, reason=RevocationReason.USER_REVOKED, except_uuid=command.except_session_uuid
        )

        for item in revoked:
            await write_revocation_markers(self.cache, item)
            await self.event_bus.publish(
                SessionRevokedEvent(
                    session_uuid=item.uuid or "", user_id=item.user_id, reason=RevocationReason.USER_REVOKED.value
                )
            )

        return RevokeOtherSessionsResult(revoked_count=len(revoked))
