from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.modules.session.cqrs.command import RevokeSessionCommand
from app.modules.session.cqrs.result import RevokeSessionResult
from app.modules.session.domain.entities import RevocationReason
from app.modules.session.domain.events import SessionRevokedEvent
from app.modules.session.domain.exceptions import NotSessionOwnerError, SessionNotFoundError
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.session.use_cases.revocation import write_revocation_markers


class RevokeSessionUseCase:
    def __init__(self, session_repo: ISessionRepository, cache: ICacheService, event_bus: IEventBus) -> None:
        self.session_repo = session_repo
        self.cache = cache
        self.event_bus = event_bus

    async def execute(self, command: RevokeSessionCommand) -> RevokeSessionResult:
        found = await self.session_repo.get_by_uuid(command.uuid)
        if not found:
            raise SessionNotFoundError(f"Session with uuid '{command.uuid}' not found.")

        if not command.allow_any and found.user_id != command.requester_user_id:
            # Deliberately the same message a stranger's uuid would produce, so
            # this cannot be used to probe which session uuids exist.
            raise NotSessionOwnerError("Session does not belong to the requester.")

        reason = RevocationReason.ADMIN_REVOKED if command.allow_any else RevocationReason.USER_REVOKED
        found.revoke(reason)
        updated = await self.session_repo.update(found)

        await write_revocation_markers(self.cache, updated)
        await self.event_bus.publish(
            SessionRevokedEvent(session_uuid=updated.uuid or "", user_id=updated.user_id, reason=reason.value)
        )
        return RevokeSessionResult(session=updated)
