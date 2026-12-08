"""Redis-backed fixed-window rate limiting.

Used to protect unauthenticated and abuse-prone endpoints (registration,
OTP issuance, OTP verification). Fails **open** when Redis is unavailable:
a cache outage must not take the API down, and every limited endpoint has
its own authorization or validation behind it.
"""

import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import Depends, Request

from app.core.cache import ICacheService, NullCache
from app.core.exceptions import AppException

logger = logging.getLogger(__name__)


def get_cache(request: Request) -> ICacheService:
    """The app's cache, or a no-op one when the lifespan has not run.

    Keeps the limiter usable in tests and in any context that mounts the app
    without startup, rather than raising on a missing ``app.state``.
    """
    cache = getattr(request.app.state, "cache_service", None)
    if cache is None:
        return NullCache()
    return cache  # type: ignore[no-any-return]


def client_ip(request: Request) -> str:
    """Best-effort client IP, honouring proxy headers when configured.

    The value is used only as a rate-limit bucket, never for authorization,
    so a spoofed header can at worst give the caller their own bucket.
    """
    from app.core.settings import settings

    if settings.TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()[:45]
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()[:45]
    return request.client.host if request.client else "unknown"


async def _hit(cache: ICacheService, key: str, limit: int, window_seconds: int) -> None:
    """Count one request in the current fixed window; raise once over limit."""
    bucket = int(time.time()) // window_seconds
    full_key = f"ratelimit:{key}:{bucket}"
    try:
        current = await cache.get(full_key)
        count = int(current) + 1 if current is not None else 1
        if count > limit:
            raise AppException(
                code="RATE_LIMIT_EXCEEDED", status_code=429, detail="Too many requests. Please try again later."
            )
        await cache.set(full_key, count, window_seconds)
    except AppException:
        raise
    except Exception:
        logger.warning("Rate limit check failed for %s; allowing request", key, exc_info=True)


def rate_limit(limit: int, window_seconds: int, scope: str) -> Callable[..., Awaitable[None]]:
    """Dependency factory limiting a caller to ``limit`` requests per window.

    Buckets by client IP. Use a distinct ``scope`` per endpoint so limits do
    not bleed across routes.
    """

    async def _dependency(request: Request, cache: ICacheService = Depends(get_cache)) -> None:
        await _hit(cache, f"{scope}:ip:{client_ip(request)}", limit, window_seconds)

    return _dependency


def rate_limit_by_identifier(
    limit: int, window_seconds: int, scope: str
) -> Callable[[str, ICacheService], Awaitable[None]]:
    """Limit by a caller-supplied identifier (an email, a user uuid).

    Call this from inside a handler once the identifier is known, in addition
    to an IP-based limit. Guards against one address being targeted from many
    IPs, which an IP-only limit cannot see.
    """

    async def _check(identifier: str, cache: ICacheService) -> None:
        await _hit(cache, f"{scope}:id:{identifier.lower()}", limit, window_seconds)

    return _check


def rate_limit_by_user(
    limit: int, window_seconds: int, scope: str
) -> Callable[..., Awaitable[None]]:
    """Rate-limit authenticated callers independently by user ID."""

    from app.modules.auth.api.dependencies import require_authenticated_user

    async def _dependency(
        user=Depends(require_authenticated_user),
        cache: ICacheService = Depends(get_cache),
    ) -> None:
        user_id = getattr(user, "id", None)
        if user_id is None:
            raise AppException(
                code="AUTHENTICATION_REQUIRED",
                status_code=401,
                detail="Authentication required.",
            )
        await _hit(
            cache,
            f"{scope}:user:{user_id}",
            limit,
            window_seconds,
        )

    return _dependency