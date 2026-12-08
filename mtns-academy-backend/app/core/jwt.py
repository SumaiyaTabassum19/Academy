from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt

from app.core.settings import settings


@dataclass(frozen=True)
class TokenPair:
    """A freshly minted access/refresh pair and the identifiers behind it.

    The JTIs are returned rather than discarded so callers can record or
    blacklist them without decoding the tokens again.
    """

    access_token: str
    access_jti: str
    refresh_token: str
    refresh_jti: str
    access_expires_at: datetime
    refresh_expires_at: datetime


class JWTService:
    """Symmetric JWT token creation and verification using PyJWT (HS256).

    Configurable via environment variables read from ``settings`` at runtime.
    Produces two distinct token types:

    - **Access token**: short-lived (default 15 minutes), used to authenticate API requests.
    - **Refresh token**: long-lived (default 7 days), used to obtain new access tokens.
    """

    def __init__(
        self,
        secret_key: str | None = None,
        algorithm: str | None = None,
        access_expire_minutes: int | None = None,
        refresh_expire_days: int | None = None,
    ) -> None:
        self._secret_key = secret_key or settings.JWT_SECRET_KEY
        self._algorithm = algorithm or settings.ALGORITHM
        self._access_expire_minutes = access_expire_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
        self._refresh_expire_days = refresh_expire_days or settings.REFRESH_TOKEN_EXPIRE_DAYS

    def create_access_token(self, user_uuid: str, session_id: str | None = None, jti: str | None = None) -> str:
        """Create a short-lived access token for the given user.

        Args:
            user_uuid: The user's UUID v7 identifier.
            session_id: Device session this token belongs to. Emitted as the
                ``sid`` claim; omitted entirely when ``None`` so a token
                without ``sid`` is unambiguously a legacy, sessionless one.
            jti: Pre-generated token id. Defaults to a fresh uuid4.

        Returns:
            A signed JWT string with ``type: "access"``, valid for
            ``ACCESS_TOKEN_EXPIRE_MINUTES``.
        """
        now = datetime.now(UTC)
        payload: dict[str, Any] = {
            "sub": user_uuid,
            "type": "access",
            "jti": jti or str(uuid4()),
            "iat": now,
            "exp": now + timedelta(minutes=self._access_expire_minutes),
        }
        if session_id is not None:
            payload["sid"] = session_id
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def create_refresh_token(self, user_uuid: str, session_id: str | None = None, jti: str | None = None) -> str:
        """Create a long-lived refresh token for the given user.

        Args:
            user_uuid: The user's UUID v7 identifier.
            session_id: Device session this token belongs to, emitted as ``sid``.
            jti: Pre-generated token id. Defaults to a fresh uuid4.

        Returns:
            A signed JWT string with ``type: "refresh"``, valid for
            ``REFRESH_TOKEN_EXPIRE_DAYS``.
        """
        now = datetime.now(UTC)
        payload: dict[str, Any] = {
            "sub": user_uuid,
            "type": "refresh",
            "jti": jti or str(uuid4()),
            "iat": now,
            "exp": now + timedelta(days=self._refresh_expire_days),
        }
        if session_id is not None:
            payload["sid"] = session_id
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode(self, token: str) -> dict[str, Any]:
        """Decode and verify a JWT token.

        Args:
            token: The signed JWT string.

        Returns:
            The decoded payload dict.

        Raises:
            jwt.ExpiredSignatureError: Token has expired.
            jwt.InvalidTokenError: Token is malformed or signature is invalid.
        """
        return jwt.decode(token, self._secret_key, algorithms=[self._algorithm])

    def create_token_pair(self, user_uuid: str, session_id: str | None = None) -> TokenPair:
        """Create both tokens in a single call, bound to one device session.

        Args:
            user_uuid: The user's UUID v7 identifier.
            session_id: Device session both tokens belong to, emitted as ``sid``.

        Returns:
            A ``TokenPair`` carrying both tokens, both JTIs, and both expiries.
        """
        now = datetime.now(UTC)
        access_jti = str(uuid4())
        refresh_jti = str(uuid4())
        return TokenPair(
            access_token=self.create_access_token(user_uuid, session_id=session_id, jti=access_jti),
            access_jti=access_jti,
            refresh_token=self.create_refresh_token(user_uuid, session_id=session_id, jti=refresh_jti),
            refresh_jti=refresh_jti,
            access_expires_at=now + timedelta(minutes=self._access_expire_minutes),
            refresh_expires_at=now + timedelta(days=self._refresh_expire_days),
        )
