import logging
from datetime import UTC, datetime
from typing import Any

import jwt as pyjwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import ICacheService
from app.core.database import get_db
from app.core.event_bus import IEventBus
from app.core.jwt import JWTService
from app.core.settings import settings
from app.modules.auth.domain.exception import (
    InvalidTokenError,
    PermissionDeniedError,
    SessionRevokedError,
    TokenBlacklistedError,
    TokenExpiredError,
)
from app.modules.auth.use_cases.login import LoginUseCase
from app.modules.auth.use_cases.logout import LogoutUseCase
from app.modules.auth.use_cases.profile import GetProfileUseCase
from app.modules.auth.use_cases.update_profile import UpdateProfileUseCase
from app.modules.auth.use_cases.refresh import RefreshTokenUseCase
from app.modules.otp.domain.interfaces import IOtpRepository
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=True)
optional_security = HTTPBearer(auto_error=False)


def get_jwt_service() -> JWTService:
    """Dependency provider for ``JWTService``.

    Returns:
        A ``JWTService`` instance configured via settings defaults.
    """
    return JWTService()


def get_cache_service(request: Request) -> ICacheService:
    """Dependency provider for the application's cache service.

    Retrieves the ``ICacheService`` instance stored on ``app.state``
    during application startup.

    Args:
        request: The incoming HTTP request.

    Returns:
        Either a ``RedisCache`` or ``NullCache`` instance.
    """
    return request.app.state.cache_service


def get_event_bus(request: Request) -> IEventBus:
    """Dependency provider for the application's event bus.

    Args:
        request: The incoming HTTP request.

    Returns:
        The ``InMemoryEventBus`` instance stored on ``app.state``.
    """
    return request.app.state.event_bus


async def get_user_repo(db: AsyncSession = Depends(get_db)) -> IUserRepository:
    """Dependency provider for the user repository.

    Args:
        db: An async SQLAlchemy session.

    Returns:
        A ``SQLAlchemyUserRepository`` bound to the session.
    """
    return SQLAlchemyUserRepository(db)


async def get_rbac_repo(db: AsyncSession = Depends(get_db)) -> IRbacRepository:
    """Dependency provider for the RBAC repository.

    Args:
        db: An async SQLAlchemy session.

    Returns:
        A ``SQLAlchemyRbacRepository`` bound to the session.
    """
    return SQLAlchemyRbacRepository(db)


async def get_session_repo(db: AsyncSession = Depends(get_db)) -> ISessionRepository:
    # Function-local import mirrors get_otp_repo: the session module's router
    # imports app.core.auth, so a top-level import here would be a cycle.
    from app.modules.session.infrastructure.persistence.repository import SQLAlchemySessionRepository

    return SQLAlchemySessionRepository(db)


async def get_otp_repo(db: AsyncSession = Depends(get_db)) -> IOtpRepository:
    from app.modules.otp.infrastructure.persistence.repository import SQLAlchemyOtpRepository

    return SQLAlchemyOtpRepository(db)


async def get_login_use_case(
    repo: IUserRepository = Depends(get_user_repo),
    cache: ICacheService = Depends(get_cache_service),
    jwt: JWTService = Depends(get_jwt_service),
    event_bus: IEventBus = Depends(get_event_bus),
    session_repo: ISessionRepository = Depends(get_session_repo),
    otp_repo: IOtpRepository = Depends(get_otp_repo),
) -> LoginUseCase:
    """Dependency provider for ``LoginUseCase``.

    Wires together the user repository, cache, JWT service, and event bus.
    """
    return LoginUseCase(
        user_repo=repo, cache=cache, jwt=jwt, event_bus=event_bus, session_repo=session_repo, otp_repo=otp_repo
    )


async def get_refresh_use_case(
    jwt: JWTService = Depends(get_jwt_service),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
    repo: IUserRepository = Depends(get_user_repo),
    session_repo: ISessionRepository = Depends(get_session_repo),
) -> RefreshTokenUseCase:
    """Dependency provider for ``RefreshTokenUseCase``.

    Wires together the JWT service, cache, event bus, and user repository.
    """
    return RefreshTokenUseCase(jwt=jwt, cache=cache, event_bus=event_bus, user_repo=repo, session_repo=session_repo)


async def get_logout_use_case(
    jwt: JWTService = Depends(get_jwt_service),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
    session_repo: ISessionRepository = Depends(get_session_repo),
) -> LogoutUseCase:
    """Dependency provider for ``LogoutUseCase``.

    Wires together the JWT service, cache, and event bus.
    """
    return LogoutUseCase(jwt=jwt, cache=cache, event_bus=event_bus, session_repo=session_repo)


async def get_profile_use_case(
    repo: IUserRepository = Depends(get_user_repo), cache: ICacheService = Depends(get_cache_service)
) -> GetProfileUseCase:
    return GetProfileUseCase(user_repo=repo, cache=cache)


async def get_update_profile_use_case(
    repo: IUserRepository = Depends(get_user_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
) -> UpdateProfileUseCase:
    return UpdateProfileUseCase(user_repo=repo, cache=cache, event_bus=event_bus)


async def get_send_activation_otp_use_case(
    user_repo: IUserRepository = Depends(get_user_repo),
    otp_repo=Depends(get_otp_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
):
    from app.modules.auth.use_cases.send_activation_otp import SendActivationOtpUseCase

    return SendActivationOtpUseCase(user_repo=user_repo, otp_repo=otp_repo, cache=cache, event_bus=event_bus)


async def get_activate_account_use_case(
    user_repo: IUserRepository = Depends(get_user_repo),
    otp_repo: IOtpRepository = Depends(get_otp_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
    jwt: JWTService = Depends(get_jwt_service),
    session_repo: ISessionRepository = Depends(get_session_repo),
):
    from app.modules.auth.use_cases.activate_account import ActivateAccountUseCase

    return ActivateAccountUseCase(
        user_repo=user_repo, otp_repo=otp_repo, cache=cache, event_bus=event_bus, jwt=jwt, session_repo=session_repo
    )


SESSION_REVOKED_KEY = "session:revoked:{sid}"
SESSION_VALID_KEY = "session:valid:{sid}"


async def _cache_exists_safe(cache: ICacheService, key: str) -> bool:
    """Cache probe that can never fail a request.

    A miss and a cache outage return the same thing on purpose, so the caller
    falls through to Postgres rather than raising. Without this, a Redis that
    dies mid-flight turns every authenticated request into a 500.
    """
    try:
        return await cache.exists(key)
    except Exception:
        return False


async def _cache_set_safe(cache: ICacheService, key: str, ttl: int) -> None:
    try:
        await cache.set(key, "1", ttl)
    except Exception:
        logger.warning("Could not memoize session state for %s", key, exc_info=True)


async def _verify_session(payload: dict[str, Any], cache: ICacheService, session_repo: ISessionRepository) -> None:
    """Reject the request if the token's device session is no longer active.

    Check order is load-bearing:
      1. no ``sid`` -> token predates sessions, allow (backwards compatibility)
      2. ``session:revoked`` hit -> revoked, reject immediately, no DB read
      3. ``session:valid`` hit  -> active, allow, no DB read
      4. otherwise -> Postgres decides, and the answer is memoized

    Step 4 is reached whenever Redis is missing, down, or has evicted the key,
    which is what lets revocation keep working with Redis fully offline while
    a cache outage never locks anybody out.
    """
    sid = payload.get("sid")
    if not sid:
        return

    if await _cache_exists_safe(cache, SESSION_REVOKED_KEY.format(sid=sid)):
        raise SessionRevokedError("Session has been revoked.")

    if await _cache_exists_safe(cache, SESSION_VALID_KEY.format(sid=sid)):
        return

    user_session = await session_repo.get_by_uuid(sid)
    if user_session is None or not user_session.is_active():
        ttl = 3600
        if user_session is not None:
            ttl = max(int((user_session.expires_at - datetime.now(UTC)).total_seconds()), 1)
        await _cache_set_safe(cache, SESSION_REVOKED_KEY.format(sid=sid), ttl)
        raise SessionRevokedError("Session has been revoked.")

    await _cache_set_safe(cache, SESSION_VALID_KEY.format(sid=sid), settings.SESSION_CACHE_TTL_SECONDS)


async def get_current_session_uuid(
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_security),
    jwt_service: JWTService = Depends(get_jwt_service),
) -> str | None:
    """The caller's own session uuid, for flagging "this device" in listings.

    Never authoritative - the sibling guard has already validated the token.
    """
    if credentials is None:
        return None
    try:
        return jwt_service.decode(credentials.credentials).get("sid")
    except Exception:
        return None


async def require_authenticated(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    jwt_service: JWTService = Depends(get_jwt_service),
    cache: ICacheService = Depends(get_cache_service),
    session_repo: ISessionRepository = Depends(get_session_repo),
) -> str:
    """Require a valid access token and return the authenticated user's UUID.

    Validates the token cryptographically, checks the token type, and
    verifies the token has not been blacklisted (e.g. via logout).
    Does NOT check account status — use ``require_authenticated_user`` for that.

    Args:
        credentials: The parsed Bearer token from the ``Authorization`` header.
        jwt_service: JWT service for token verification.
        cache: Cache service for blacklist lookup.

    Returns:
        The authenticated user's UUID as a string.

    Raises:
        InvalidTokenError: Token is malformed, wrong type, or expired.
        TokenExpiredError: The access token has expired.
        TokenBlacklistedError: The access token has been revoked via logout.
    """
    token = credentials.credentials
    try:
        payload = jwt_service.decode(token)
    except pyjwt.ExpiredSignatureError:
        raise TokenExpiredError("Access token has expired.") from None
    except pyjwt.InvalidTokenError:
        raise InvalidTokenError("Invalid access token.") from None

    if payload.get("type") != "access":
        raise InvalidTokenError("Token is not an access token.")

    jti = payload["jti"]
    if await _cache_exists_safe(cache, f"token:blacklist:{jti}"):
        raise TokenBlacklistedError("Access token has been revoked.")

    await _verify_session(payload, cache, session_repo)

    return payload["sub"]


async def require_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    jwt_service: JWTService = Depends(get_jwt_service),
    repo: IUserRepository = Depends(get_user_repo),
    cache: ICacheService = Depends(get_cache_service),
    session_repo: ISessionRepository = Depends(get_session_repo),
) -> User:
    """Require an active, authenticated user and return the ``User`` domain entity.

    Extracts the ``Authorization: Bearer <token>`` header, decodes the
    access token, checks the blacklist, looks up the user by UUID, and
    returns the domain entity. Also verifies the account is active (not
    suspended or inactive). Use this dependency on any protected route
    that needs the full user.

    Args:
        credentials: The parsed Bearer token from the ``Authorization`` header.
        jwt_service: JWT service for token verification.
        repo: User repository for user lookup.
        cache: Cache service for blacklist lookup.

    Returns:
        The authenticated ``User`` domain entity.

    Raises:
        InvalidTokenError: Token is malformed, wrong type, user not found, or account is suspended/inactive.
        TokenExpiredError: The access token has expired.
        TokenBlacklistedError: The access token has been revoked via logout.
    """
    token = credentials.credentials
    try:
        payload = jwt_service.decode(token)
    except pyjwt.ExpiredSignatureError:
        raise TokenExpiredError("Access token has expired.") from None
    except pyjwt.InvalidTokenError:
        raise InvalidTokenError("Invalid access token.") from None

    if payload.get("type") != "access":
        raise InvalidTokenError("Token is not an access token.")

    jti = payload["jti"]
    if await _cache_exists_safe(cache, f"token:blacklist:{jti}"):
        raise TokenBlacklistedError("Access token has been revoked.")

    # Ahead of the user lookup so a revoked session short-circuits one query.
    await _verify_session(payload, cache, session_repo)

    user_uuid = payload["sub"]
    user = await repo.get_by_uuid(user_uuid)
    if not user:
        raise InvalidTokenError("User not found.")

    if user.status == UserStatus.SUSPENDED:
        raise InvalidTokenError("Account is suspended.")
    if user.status == UserStatus.INACTIVE:
        raise InvalidTokenError("Account is deactivated.")

    return user


def require_permission(permission: str):
    """Factory that returns a FastAPI dependency enforcing a specific permission.

    Usage::

        @router.post("/users", dependencies=[Depends(require_permission("user:create"))])
        async def create_user(...):
            ...

    Superusers bypass all permission checks automatically.

    Permission lookups are cached per-user for 5 minutes to avoid
    hitting the database on every protected request.
    """
    

    async def _dependency(
        user: User = Depends(require_authenticated_user),
        rbac_repo: IRbacRepository = Depends(get_rbac_repo),
        cache: ICacheService = Depends(get_cache_service),
    ) -> User:
        if user.is_superuser:
            return user

        assert user.id is not None
        cache_key = f"user_permissions:{user.id}"
        cached_perms = await cache.get(cache_key)

        if cached_perms is not None:
            has_perm = permission in cached_perms
        else:
            perms = await rbac_repo.get_user_permissions(user.id)
            perm_names = [p.name for p in perms]
            await cache.set(cache_key, perm_names, ttl=300)
            has_perm = permission in perm_names

        if not has_perm:
            raise PermissionDeniedError(f"Permission '{permission}' required.")
        return user

    return _dependency


async def _has_permission(user: User, permission: str, rbac_repo: IRbacRepository, cache: ICacheService) -> bool:
    if user.is_superuser:
        return True
    assert user.id is not None

    cache_key = f"user_permissions:{user.id}"
    cached_perms = await cache.get(cache_key)
    if cached_perms is not None:
        return permission in cached_perms

    perm_names = [p.name for p in await rbac_repo.get_user_permissions(user.id)]
    await cache.set(cache_key, perm_names, ttl=300)
    return permission in perm_names


async def require_superadmin(
    user: User = Depends(require_authenticated_user),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
) -> User:
    """Allow only active users explicitly assigned the superadmin RBAC role."""

    if (
        user.id is None
        or user.deleted_at is not None
        or user.status != UserStatus.ACTIVE
    ):
        raise PermissionDeniedError("Active superadmin access required.")

    has_superadmin_role = await rbac_repo.user_has_role(
        user.id,
        "superadmin",
    )

    if not has_superadmin_role:
        raise PermissionDeniedError("Superadmin role required.")

    return user


def has_permission(permission: str):
    """Like `require_permission`, but answers instead of refusing.

    For a route that is open to a wider group but behaves differently for one of
    them -- an editor who may act on someone else's blog post, say. Reads the
    same cache entry `require_permission` populates, so a route using both does
    not pay twice.
    """

    async def _dependency(
        user: User = Depends(require_authenticated_user),
        rbac_repo: IRbacRepository = Depends(get_rbac_repo),
        cache: ICacheService = Depends(get_cache_service),
    ) -> bool:
        return await _has_permission(user, permission, rbac_repo, cache)

    return _dependency


async def get_request_login_otp_use_case(
    user_repo: IUserRepository = Depends(get_user_repo),
    otp_repo: IOtpRepository = Depends(get_otp_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
):
    from app.modules.auth.use_cases.request_login_otp import RequestLoginOtpUseCase

    return RequestLoginOtpUseCase(user_repo=user_repo, otp_repo=otp_repo, cache=cache, event_bus=event_bus)


async def get_verify_login_otp_use_case(
    user_repo: IUserRepository = Depends(get_user_repo),
    otp_repo: IOtpRepository = Depends(get_otp_repo),
    cache: ICacheService = Depends(get_cache_service),
    jwt: JWTService = Depends(get_jwt_service),
    event_bus: IEventBus = Depends(get_event_bus),
    session_repo: ISessionRepository = Depends(get_session_repo),
):
    from app.modules.auth.use_cases.verify_login_otp import VerifyEmailOtpLoginUseCase
    from app.modules.otp.domain.value_objects import OtpType

    return VerifyEmailOtpLoginUseCase(
        user_repo=user_repo,
        otp_repo=otp_repo,
        cache=cache,
        jwt=jwt,
        event_bus=event_bus,
        session_repo=session_repo,
        otp_type=OtpType.LOGIN,
    )


async def get_verify_two_factor_use_case(
    user_repo: IUserRepository = Depends(get_user_repo),
    otp_repo: IOtpRepository = Depends(get_otp_repo),
    cache: ICacheService = Depends(get_cache_service),
    jwt: JWTService = Depends(get_jwt_service),
    event_bus: IEventBus = Depends(get_event_bus),
    session_repo: ISessionRepository = Depends(get_session_repo),
):
    from app.modules.auth.use_cases.verify_login_otp import VerifyEmailOtpLoginUseCase
    from app.modules.otp.domain.value_objects import OtpType

    # A distinct OTP type, so a passwordless code can never satisfy a
    # two-factor challenge or the other way round.
    return VerifyEmailOtpLoginUseCase(
        user_repo=user_repo,
        otp_repo=otp_repo,
        cache=cache,
        jwt=jwt,
        event_bus=event_bus,
        session_repo=session_repo,
        otp_type=OtpType.TWO_FACTOR,
    )


async def get_set_two_factor_use_case(
    user_repo: IUserRepository = Depends(get_user_repo),
    cache: ICacheService = Depends(get_cache_service),
    event_bus: IEventBus = Depends(get_event_bus),
):
    from app.modules.auth.use_cases.set_two_factor import SetTwoFactorUseCase

    return SetTwoFactorUseCase(user_repo=user_repo, cache=cache, event_bus=event_bus)
