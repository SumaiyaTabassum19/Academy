"""Minting a token pair and recording the device session behind it.

Four flows end in a signed-in user — password login, passwordless OTP login,
two-factor verification, and account activation. They all issue tokens the same
way, so that logic lives here instead of being repeated (and drifting) in each.
"""

import uuid_utils

from app.core.cache import ICacheService
from app.core.jwt import JWTService, TokenPair
from app.core.request_context import DeviceInfo
from app.core.settings import settings
from app.modules.session.domain.entities import RevocationReason, UserSession
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.session.use_cases.revocation import write_revocation_markers
from app.modules.user.domain.entities import User


class SessionIssuer:
    def __init__(self, session_repo: ISessionRepository, jwt: JWTService, cache: ICacheService) -> None:
        self._session_repo = session_repo
        self._jwt = jwt
        self._cache = cache

    async def issue(self, user: User, device: DeviceInfo) -> tuple[TokenPair, str]:
        """Create a session row for this device and mint tokens bound to it.

        Returns the pair and the session uuid, which is also the tokens' ``sid``.
        """
        assert user.id is not None, "User must be persisted before a session can be issued."

        # Generated up front so it can go into the tokens as `sid` before the
        # row exists — one INSERT, no update-after-insert.
        session_uuid = str(uuid_utils.uuid7())
        pair = self._jwt.create_token_pair(str(user.uuid), session_id=session_uuid)

        await self._enforce_session_limit(user.id)

        await self._session_repo.create(
            UserSession(
                uuid=session_uuid,
                user_id=user.id,
                refresh_jti=pair.refresh_jti,
                expires_at=pair.refresh_expires_at,
                device_label=device.device_label,
                user_agent=device.user_agent,
                ip_address=device.ip_address,
            )
        )
        return pair, session_uuid

    async def _enforce_session_limit(self, user_id: int) -> None:
        limit = settings.MAX_ACTIVE_SESSIONS
        if not limit:
            return

        active = await self._session_repo.count_active_for_user(user_id)
        if active < limit:
            return

        sessions, _ = await self._session_repo.list_for_user(user_id)
        oldest = sorted(
            (s for s in sessions if s.is_active()), key=lambda s: s.last_active_at or s.created_at or s.expires_at
        )[: active - limit + 1]

        for stale in oldest:
            stale.revoke(RevocationReason.MAX_SESSIONS)
            await self._session_repo.update(stale)
            await write_revocation_markers(self._cache, stale)
