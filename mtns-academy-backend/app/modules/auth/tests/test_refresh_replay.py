"""Refresh-token rotation, replay detection, and the credential-cache trap."""

import pytest

from app.core.cache import ICacheService
from app.modules.auth.cqrs.command import LoginCommand, RefreshTokenCommand
from app.modules.auth.domain.events import UserRefreshedTokenEvent
from app.modules.auth.domain.exception import RefreshTokenReplayError, SessionRevokedError
from app.modules.auth.tests.conftest import make_user
from app.modules.auth.use_cases.login import LoginUseCase
from app.modules.auth.use_cases.refresh import RefreshTokenUseCase
from app.modules.session.domain.entities import RevocationReason


class DictCache(ICacheService):
    """A real, working cache — needed to exercise credential caching."""

    def __init__(self) -> None:
        self.store: dict[str, object] = {}

    async def get(self, key):
        return self.store.get(key)

    async def set(self, key, value, ttl):
        self.store[key] = value

    async def delete(self, key):
        self.store.pop(key, None)

    async def exists(self, key):
        return key in self.store

    async def set_ttl(self, key, value, ttl):
        self.store[key] = value


def _login_uc(user_repo, cache, jwt_service, event_bus, session_repo, otp_repo):
    return LoginUseCase(
        user_repo=user_repo,
        cache=cache,
        jwt=jwt_service,
        event_bus=event_bus,
        session_repo=session_repo,
        otp_repo=otp_repo,
    )


def _refresh_uc(jwt_service, cache, event_bus, user_repo, session_repo):
    return RefreshTokenUseCase(
        jwt=jwt_service, cache=cache, event_bus=event_bus, user_repo=user_repo, session_repo=session_repo
    )


@pytest.mark.asyncio
async def test_second_login_within_the_cache_window_still_creates_a_session(
    user_repo, jwt_service, event_bus, session_repo, otp_repo, monkeypatch
) -> None:
    """Regression: the credential cache must carry the user's id.

    ``_get_user`` rebuilds a User from ``auth:credentials:{email}``. If that
    payload omits ``id``, the second login inside the 5-minute window builds a
    user with ``id=None`` and the session insert violates its NOT NULL foreign
    key — so logins would work exactly once per window.
    """
    import app.modules.auth.use_cases.login as login_module

    monkeypatch.setattr(login_module, "verify_password", lambda pw, hp: True)
    monkeypatch.setattr(login_module, "need_to_rehash", lambda hp: False)

    user = await user_repo.create(make_user(email="cached@example.com"))
    cache = DictCache()
    use_case = _login_uc(user_repo, cache, jwt_service, event_bus, session_repo, otp_repo)

    first = await use_case.execute(LoginCommand(email="cached@example.com", password="pw"))
    assert first.tokens is not None
    assert "auth:credentials:cached@example.com" in cache.store

    second = await use_case.execute(LoginCommand(email="cached@example.com", password="pw"))
    assert second.tokens is not None
    assert await session_repo.count_active_for_user(user.id) == 2


@pytest.mark.asyncio
async def test_rotation_advances_the_session_and_reports_the_new_jti(
    user_repo, jwt_service, event_bus, session_repo, otp_repo, monkeypatch
) -> None:
    import app.modules.auth.use_cases.login as login_module

    monkeypatch.setattr(login_module, "verify_password", lambda pw, hp: True)
    monkeypatch.setattr(login_module, "need_to_rehash", lambda hp: False)

    await user_repo.create(make_user(email="rot@example.com"))
    cache = DictCache()
    login = await _login_uc(user_repo, cache, jwt_service, event_bus, session_repo, otp_repo).execute(
        LoginCommand(email="rot@example.com", password="pw")
    )
    assert login.tokens is not None
    # Capture the value, not the row: the in-memory fake hands back the same
    # object, so holding the entity would alias the rotation being tested.
    original_jti = (await session_repo.get_by_uuid(login.tokens.session_uuid)).refresh_jti

    seen: list[UserRefreshedTokenEvent] = []

    async def handler(event: UserRefreshedTokenEvent) -> None:
        seen.append(event)

    event_bus.subscribe(UserRefreshedTokenEvent, handler)

    result = await _refresh_uc(jwt_service, cache, event_bus, user_repo, session_repo).execute(
        RefreshTokenCommand(refresh_token=login.tokens.refresh_token)
    )

    rotated = await session_repo.get_by_uuid(login.tokens.session_uuid)
    assert rotated.refresh_jti != original_jti
    assert rotated.previous_refresh_jti == original_jti
    # The sid survives rotation, so the device keeps its identity.
    assert jwt_service.decode(result.refresh_token)["sid"] == login.tokens.session_uuid
    # Regression: old_jti and new_jti used to be the same value.
    assert seen[0].old_jti != seen[0].new_jti
    assert seen[0].new_jti == rotated.refresh_jti


@pytest.mark.asyncio
async def test_replaying_a_rotated_token_revokes_the_whole_session(
    user_repo, jwt_service, event_bus, session_repo, otp_repo, monkeypatch
) -> None:
    import app.modules.auth.use_cases.login as login_module

    monkeypatch.setattr(login_module, "verify_password", lambda pw, hp: True)
    monkeypatch.setattr(login_module, "need_to_rehash", lambda hp: False)
    monkeypatch.setattr("app.core.settings.settings.REFRESH_REPLAY_GRACE_SECONDS", 0)

    await user_repo.create(make_user(email="replay@example.com"))
    cache = DictCache()
    login = await _login_uc(user_repo, cache, jwt_service, event_bus, session_repo, otp_repo).execute(
        LoginCommand(email="replay@example.com", password="pw")
    )
    assert login.tokens is not None
    stolen = login.tokens.refresh_token

    refresh = _refresh_uc(jwt_service, cache, event_bus, user_repo, session_repo)
    fresh = await refresh.execute(RefreshTokenCommand(refresh_token=stolen))

    with pytest.raises(RefreshTokenReplayError):
        await refresh.execute(RefreshTokenCommand(refresh_token=stolen))

    killed = await session_repo.get_by_uuid(login.tokens.session_uuid)
    assert killed.revoked_reason == RevocationReason.REPLAY_DETECTED.value
    # The legitimate holder loses access too — that is the point of the rule.
    with pytest.raises(SessionRevokedError):
        await refresh.execute(RefreshTokenCommand(refresh_token=fresh.refresh_token))


@pytest.mark.asyncio
async def test_replay_inside_the_grace_window_is_tolerated(
    user_repo, jwt_service, event_bus, session_repo, otp_repo, monkeypatch
) -> None:
    """Two browser tabs refreshing at once must not self-revoke the user."""
    import app.modules.auth.use_cases.login as login_module

    monkeypatch.setattr(login_module, "verify_password", lambda pw, hp: True)
    monkeypatch.setattr(login_module, "need_to_rehash", lambda hp: False)
    monkeypatch.setattr("app.core.settings.settings.REFRESH_REPLAY_GRACE_SECONDS", 30)

    await user_repo.create(make_user(email="tabs@example.com"))
    cache = DictCache()
    login = await _login_uc(user_repo, cache, jwt_service, event_bus, session_repo, otp_repo).execute(
        LoginCommand(email="tabs@example.com", password="pw")
    )
    assert login.tokens is not None

    refresh = _refresh_uc(jwt_service, cache, event_bus, user_repo, session_repo)
    await refresh.execute(RefreshTokenCommand(refresh_token=login.tokens.refresh_token))

    # The blacklist would reject it; the point is that it is not a *replay*.
    with pytest.raises(Exception) as exc_info:
        await refresh.execute(RefreshTokenCommand(refresh_token=login.tokens.refresh_token))
    assert not isinstance(exc_info.value, RefreshTokenReplayError)

    survivor = await session_repo.get_by_uuid(login.tokens.session_uuid)
    assert survivor.is_active() is True
