import pytest

from app.core.cache import NullCache
from app.modules.session.cqrs.command import RevokeSessionCommand
from app.modules.session.domain.events import SessionRevokedEvent
from app.modules.session.domain.exceptions import NotSessionOwnerError, SessionAlreadyRevokedError, SessionNotFoundError
from app.modules.session.tests.conftest import make_session
from app.modules.session.use_cases.revoke_session import RevokeSessionUseCase


def _use_case(session_repo, event_bus):
    return RevokeSessionUseCase(session_repo=session_repo, cache=NullCache(), event_bus=event_bus)


@pytest.mark.asyncio
async def test_owner_can_revoke_own_session(session_repo, event_bus) -> None:
    saved = await session_repo.create(make_session(user_id=7))

    received: list[SessionRevokedEvent] = []

    async def handler(event: SessionRevokedEvent) -> None:
        received.append(event)

    event_bus.subscribe(SessionRevokedEvent, handler)

    result = await _use_case(session_repo, event_bus).execute(
        RevokeSessionCommand(uuid=saved.uuid, requester_user_id=7)
    )

    assert result.session.revoked_at is not None
    assert result.session.revoked_reason == "user_revoked"
    assert result.session.is_active() is False

    assert len(received) == 1
    assert received[0].reason == "user_revoked"


@pytest.mark.asyncio
async def test_stranger_cannot_revoke_someone_elses_session(session_repo, event_bus) -> None:
    saved = await session_repo.create(make_session(user_id=7))

    with pytest.raises(NotSessionOwnerError):
        await _use_case(session_repo, event_bus).execute(RevokeSessionCommand(uuid=saved.uuid, requester_user_id=9))

    still = await session_repo.get_by_uuid(saved.uuid)
    assert still.revoked_at is None


@pytest.mark.asyncio
async def test_admin_bypasses_ownership(session_repo, event_bus) -> None:
    saved = await session_repo.create(make_session(user_id=7))

    result = await _use_case(session_repo, event_bus).execute(
        RevokeSessionCommand(uuid=saved.uuid, requester_user_id=9, allow_any=True)
    )

    assert result.session.revoked_reason == "admin_revoked"


@pytest.mark.asyncio
async def test_unknown_uuid_raises(session_repo, event_bus) -> None:
    with pytest.raises(SessionNotFoundError):
        await _use_case(session_repo, event_bus).execute(
            RevokeSessionCommand(uuid="does-not-exist", requester_user_id=7)
        )


@pytest.mark.asyncio
async def test_revoking_twice_raises(session_repo, event_bus) -> None:
    saved = await session_repo.create(make_session(user_id=7))
    command = RevokeSessionCommand(uuid=saved.uuid, requester_user_id=7)
    await _use_case(session_repo, event_bus).execute(command)

    with pytest.raises(SessionAlreadyRevokedError):
        await _use_case(session_repo, event_bus).execute(command)
