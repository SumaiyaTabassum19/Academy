from datetime import UTC, datetime

import jwt as pyjwt

from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.core.jwt import JWTService
from app.core.settings import settings
from app.modules.auth.cqrs.command import RefreshTokenCommand
from app.modules.auth.cqrs.result import RefreshTokenResult
from app.modules.auth.domain.events import UserRefreshedTokenEvent
from app.modules.auth.domain.exception import (
    InvalidTokenError,
    RefreshTokenReplayError,
    SessionRevokedError,
    TokenBlacklistedError,
    TokenExpiredError,
)
from app.modules.session.domain.entities import RevocationReason, UserSession
from app.modules.session.domain.events import SessionRevokedEvent
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.session.use_cases.revocation import SESSION_VALID_KEY, write_revocation_markers
from app.modules.user.domain.entities import UserStatus
from app.modules.user.domain.interfaces import IUserRepository


class RefreshTokenUseCase:
    """Issue a new token pair from a valid refresh token.

    Implements **token rotation**: the presented refresh token is blacklisted
    and the session's stored JTI advances. Presenting an already-rotated token
    is treated as a stolen-token replay and revokes the whole session.
    """

    def __init__(
        self,
        jwt: JWTService,
        cache: ICacheService,
        event_bus: IEventBus,
        user_repo: IUserRepository,
        session_repo: ISessionRepository,
    ):
        self._jwt = jwt
        self._cache = cache
        self._event_bus = event_bus
        self._user_repo = user_repo
        self._session_repo = session_repo

    async def execute(self, command: RefreshTokenCommand) -> RefreshTokenResult:
        """Validate a refresh token, rotate it, and issue a new pair.

        Raises:
            TokenExpiredError: The refresh token has expired.
            TokenBlacklistedError: The refresh token was previously revoked.
            SessionRevokedError: The token's device session is no longer active.
            RefreshTokenReplayError: An already-rotated token was presented.
            InvalidTokenError: The token is malformed or is not a refresh token.
        """
        try:
            payload = self._jwt.decode(command.refresh_token)
        except pyjwt.ExpiredSignatureError:
            raise TokenExpiredError("Refresh token has expired.") from None
        except pyjwt.InvalidTokenError:
            raise InvalidTokenError("Invalid refresh token.") from None

        if payload.get("type") != "refresh":
            raise InvalidTokenError("Token is not a refresh token.")

        jti = payload["jti"]
        user_uuid = payload["sub"]
        sid = payload.get("sid")

        # Deliberately ahead of the blacklist check. Rotation always blacklists
        # the consumed token, so a replay would otherwise stop at a plain 401
        # and the session-wide compromise would go unnoticed. Checking the
        # session first also means replay detection survives a lost blacklist.
        user_session = await self._resolve_session(sid, jti)

        if await self._cache.exists(f"token:blacklist:{jti}"):
            raise TokenBlacklistedError("Refresh token has been revoked.")

        user = await self._user_repo.get_by_uuid(user_uuid)
        if user is None:
            raise InvalidTokenError("User not found.")
        if user.status == UserStatus.SUSPENDED:
            raise InvalidTokenError("Account is suspended.")
        if user.status == UserStatus.INACTIVE:
            raise InvalidTokenError("Account is deactivated.")

        remaining = int(payload["exp"] - datetime.now(UTC).timestamp())
        await self._cache.set(f"token:blacklist:{jti}", "1", max(remaining, 1))

        pair = self._jwt.create_token_pair(user_uuid, session_id=sid)

        if user_session is not None:
            user_session.rotate(pair.refresh_jti, pair.refresh_expires_at)
            await self._session_repo.update(user_session)
            await self._cache.set(
                SESSION_VALID_KEY.format(sid=user_session.uuid), "1", settings.SESSION_CACHE_TTL_SECONDS
            )

        await self._event_bus.publish(
            UserRefreshedTokenEvent(user_uuid=user_uuid, old_jti=jti, new_jti=pair.refresh_jti)
        )

        return RefreshTokenResult(access_token=pair.access_token, refresh_token=pair.refresh_token)

    async def _resolve_session(self, sid: str | None, jti: str) -> UserSession | None:
        """Load and validate the token's session, or None for a legacy token.

        Tokens minted before sessions existed carry no ``sid``; they keep the
        old rotate-and-blacklist behaviour and age out within the refresh
        token's lifetime rather than signing everyone out on deploy.
        """
        if not sid:
            return None

        user_session = await self._session_repo.get_by_uuid(sid)
        if user_session is None or not user_session.is_active():
            raise SessionRevokedError("Session has been revoked.")

        if not user_session.matches_jti(jti, settings.REFRESH_REPLAY_GRACE_SECONDS):
            await self._revoke_for_replay(user_session)
            raise RefreshTokenReplayError("Refresh token reuse detected; session revoked.")

        return user_session

    async def _revoke_for_replay(self, user_session: UserSession) -> None:
        # Committed in its own transaction: this method's caller raises, and the
        # request rollback would otherwise discard the revocation entirely.
        revoked = await self._session_repo.revoke_immediately(user_session, RevocationReason.REPLAY_DETECTED)
        await write_revocation_markers(self._cache, revoked)
        await self._event_bus.publish(
            SessionRevokedEvent(
                session_uuid=revoked.uuid or "", user_id=revoked.user_id, reason=RevocationReason.REPLAY_DETECTED.value
            )
        )
