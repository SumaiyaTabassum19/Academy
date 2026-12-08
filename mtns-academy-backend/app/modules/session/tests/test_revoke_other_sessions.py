import pytest

from app.core.cache import NullCache
from app.modules.session.cqrs.command import RevokeOtherSessionsCommand
from app.modules.session.tests.conftest import make_session
from app.modules.session.use_cases.revoke_other_sessions import RevokeOtherSessionsUseCase


def _use_case(session_repo, event_bus):
    return RevokeOtherSessionsUseCase(session_repo=session_repo, cache=NullCache(), event_bus=event_bus)


@pytest.mark.asyncio
async def test_revokes_every_session_except_the_current_one(session_repo, event_bus) -> None:
    current = await session_repo.create(make_session(user_id=7, refresh_jti="a"))
    await session_repo.create(make_session(user_id=7, refresh_jti="b"))
    await session_repo.create(make_session(user_id=7, refresh_jti="c"))

    result = await _use_case(session_repo, event_bus).execute(
        RevokeOtherSessionsCommand(user_id=7, except_session_uuid=current.uuid)
    )

    assert result.revoked_count == 2
    assert (await session_repo.get_by_uuid(current.uuid)).is_active() is True
    assert await session_repo.count_active_for_user(7) == 1


@pytest.mark.asyncio
async def test_leaves_other_users_alone(session_repo, event_bus) -> None:
    await session_repo.create(make_session(user_id=7, refresh_jti="a"))
    await session_repo.create(make_session(user_id=8, refresh_jti="b"))

    await _use_case(session_repo, event_bus).execute(RevokeOtherSessionsCommand(user_id=7))

    assert await session_repo.count_active_for_user(8) == 1


@pytest.mark.asyncio
async def test_second_call_is_a_no_op(session_repo, event_bus) -> None:
    await session_repo.create(make_session(user_id=7, refresh_jti="a"))
    use_case = _use_case(session_repo, event_bus)

    assert (await use_case.execute(RevokeOtherSessionsCommand(user_id=7))).revoked_count == 1
    assert (await use_case.execute(RevokeOtherSessionsCommand(user_id=7))).revoked_count == 0
