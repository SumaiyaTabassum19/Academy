"""The guard's behaviour when the cache is unavailable.

These are the tests that matter most about session revocation: Redis being
down must not lock anyone out, and must not stop a revoked device from being
rejected either. Postgres is the source of truth precisely so both hold.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.core.cache import ICacheService, NullCache
from app.core.jwt import JWTService
from app.modules.auth.api.dependencies import _verify_session
from app.modules.auth.domain.exception import SessionRevokedError
from app.modules.session.domain.entities import RevocationReason, UserSession
from app.modules.session.tests.conftest import InMemorySessionRepository, make_session


class ExplodingCache(ICacheService):
    """A cache whose server has died mid-flight: every call raises."""

    async def get(self, key: str) -> Any | None:
        raise ConnectionError("redis is gone")

    async def set(self, key: str, value: Any, ttl: int) -> None:
        raise ConnectionError("redis is gone")

    async def delete(self, key: str) -> None:
        raise ConnectionError("redis is gone")

    async def exists(self, key: str) -> bool:
        raise ConnectionError("redis is gone")

    async def set_ttl(self, key: str, value: Any, ttl: int) -> None:
        raise ConnectionError("redis is gone")


@pytest.fixture
def session_repo() -> InMemorySessionRepository:
    return InMemorySessionRepository()


@pytest.mark.asyncio
async def test_token_without_sid_is_allowed(session_repo) -> None:
    """Tokens minted before sessions existed keep working until they expire."""
    await _verify_session({"sub": "u-1"}, NullCache(), session_repo)


@pytest.mark.asyncio
async def test_active_session_passes_with_redis_down(session_repo) -> None:
    saved = await session_repo.create(make_session(user_id=1))

    # NullCache is what the app installs when Redis is unreachable at startup.
    await _verify_session({"sub": "u-1", "sid": saved.uuid}, NullCache(), session_repo)


@pytest.mark.asyncio
async def test_revoked_session_is_rejected_with_redis_down(session_repo) -> None:
    saved = await session_repo.create(make_session(user_id=1))
    saved.revoke(RevocationReason.USER_REVOKED)
    await session_repo.update(saved)

    with pytest.raises(SessionRevokedError):
        await _verify_session({"sub": "u-1", "sid": saved.uuid}, NullCache(), session_repo)


@pytest.mark.asyncio
async def test_expired_session_is_rejected(session_repo) -> None:
    stale = await session_repo.create(make_session(user_id=1))
    stale.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await session_repo.update(stale)

    with pytest.raises(SessionRevokedError):
        await _verify_session({"sub": "u-1", "sid": stale.uuid}, NullCache(), session_repo)


@pytest.mark.asyncio
async def test_unknown_sid_is_rejected(session_repo) -> None:
    with pytest.raises(SessionRevokedError):
        await _verify_session({"sub": "u-1", "sid": "never-existed"}, NullCache(), session_repo)


@pytest.mark.asyncio
async def test_cache_that_raises_falls_back_to_the_database(session_repo) -> None:
    """A dying Redis must degrade to a DB read, not a 500."""
    saved = await session_repo.create(make_session(user_id=1))

    await _verify_session({"sub": "u-1", "sid": saved.uuid}, ExplodingCache(), session_repo)

    saved.revoke(RevocationReason.LOGOUT)
    await session_repo.update(saved)
    with pytest.raises(SessionRevokedError):
        await _verify_session({"sub": "u-1", "sid": saved.uuid}, ExplodingCache(), session_repo)


@pytest.mark.asyncio
async def test_sid_is_carried_on_both_tokens(session_repo) -> None:
    jwt_service = JWTService(secret_key="test-secret-key-for-testing-only")
    pair = jwt_service.create_token_pair("u-1", session_id="sess-42")

    assert jwt_service.decode(pair.access_token)["sid"] == "sess-42"
    assert jwt_service.decode(pair.refresh_token)["sid"] == "sess-42"
    assert pair.access_jti != pair.refresh_jti


def test_replay_grace_window_accepts_the_just_rotated_token() -> None:
    session = UserSession(
        user_id=1,
        refresh_jti="new",
        expires_at=datetime.now(UTC) + timedelta(days=7),
        previous_refresh_jti="old",
        rotated_at=datetime.now(UTC),
    )

    assert session.matches_jti("new", grace_seconds=30) is True
    assert session.matches_jti("old", grace_seconds=30) is True
    assert session.matches_jti("old", grace_seconds=0) is False
    assert session.matches_jti("stolen", grace_seconds=30) is False


def test_replay_grace_window_expires() -> None:
    session = UserSession(
        user_id=1,
        refresh_jti="new",
        expires_at=datetime.now(UTC) + timedelta(days=7),
        previous_refresh_jti="old",
        rotated_at=datetime.now(UTC) - timedelta(seconds=120),
    )

    assert session.matches_jti("old", grace_seconds=30) is False
