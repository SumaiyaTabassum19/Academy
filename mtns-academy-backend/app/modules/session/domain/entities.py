from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from app.modules.session.domain.exceptions import SessionAlreadyRevokedError


class RevocationReason(StrEnum):
    LOGOUT = "logout"
    USER_REVOKED = "user_revoked"
    ADMIN_REVOKED = "admin_revoked"
    REPLAY_DETECTED = "replay_detected"
    MAX_SESSIONS = "max_sessions"


@dataclass
class UserSession:
    """One signed-in device.

    The public ``uuid`` doubles as the JWT ``sid`` claim, so it stays stable
    across refreshes while ``refresh_jti`` rotates underneath it.
    """

    user_id: int
    refresh_jti: str
    expires_at: datetime
    id: int | None = None
    uuid: str | None = None
    previous_refresh_jti: str | None = None
    rotated_at: datetime | None = None
    device_label: str | None = None
    user_agent: str | None = None
    ip_address: str | None = None
    last_active_at: datetime | None = None
    revoked_at: datetime | None = None
    revoked_reason: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def is_active(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(UTC)
        return self.revoked_at is None and self.expires_at > now

    def revoke(self, reason: RevocationReason) -> None:
        if self.revoked_at is not None:
            raise SessionAlreadyRevokedError("Session is already revoked.")
        self.revoked_at = datetime.now(UTC)
        self.revoked_reason = reason.value

    def rotate(self, new_refresh_jti: str, expires_at: datetime) -> None:
        now = datetime.now(UTC)
        self.previous_refresh_jti = self.refresh_jti
        self.refresh_jti = new_refresh_jti
        self.rotated_at = now
        self.last_active_at = now
        self.expires_at = expires_at

    def matches_jti(self, jti: str, grace_seconds: int) -> bool:
        """Whether ``jti`` is the session's current refresh token.

        The just-rotated token also counts for ``grace_seconds`` afterwards.
        Browser tabs each hold their own single-flight lock, so two tabs can
        legitimately present the same refresh token at once; without the grace
        window the loser of that race looks identical to a stolen-token replay.
        """
        if jti == self.refresh_jti:
            return True
        if grace_seconds and jti == self.previous_refresh_jti and self.rotated_at is not None:
            return (datetime.now(UTC) - self.rotated_at).total_seconds() <= grace_seconds
        return False
