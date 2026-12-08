"""Shared revocation side effects.

Four separate paths revoke a session — logout, user-initiated revoke, admin
revoke, and refresh-token replay detection. They must all write the same cache
markers or revocation silently stops working on one of them, so the writes live
here rather than being repeated at each call site.
"""

import logging
from datetime import UTC, datetime

from app.core.cache import ICacheService
from app.modules.session.domain.entities import UserSession

logger = logging.getLogger(__name__)

SESSION_REVOKED_KEY = "session:revoked:{sid}"
SESSION_VALID_KEY = "session:valid:{sid}"


def remaining_ttl(expires_at: datetime, floor: int = 1) -> int:
    return max(int((expires_at - datetime.now(UTC)).total_seconds()), floor)


async def write_revocation_markers(cache: ICacheService, user_session: UserSession) -> None:
    """Mark a revoked session in the cache, and blacklist its refresh token.

    Order matters: the positive ``session:valid`` marker is deleted *before*
    the negative one is written. Redis may evict under memory pressure, so if
    only one write survives it must be the deletion — the worst outcome is then
    a database read, never a stale allow.
    """
    if not user_session.uuid:
        return

    sid = user_session.uuid
    ttl = remaining_ttl(user_session.expires_at)
    try:
        await cache.delete(SESSION_VALID_KEY.format(sid=sid))
        await cache.set(SESSION_REVOKED_KEY.format(sid=sid), "1", ttl)
        await cache.set(f"token:blacklist:{user_session.refresh_jti}", "1", ttl)
    except Exception:
        logger.warning("Could not write revocation markers for session %s", sid, exc_info=True)
