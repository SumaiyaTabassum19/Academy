from dataclasses import dataclass, field

from app.core.request_context import DeviceInfo


@dataclass(frozen=True)
class LoginCommand:
    email: str
    password: str
    device: DeviceInfo = field(default_factory=DeviceInfo)


@dataclass(frozen=True)
class RequestLoginOtpCommand:
    """Ask for a passwordless sign-in code."""

    email: str


@dataclass(frozen=True)
class VerifyLoginOtpCommand:
    """Exchange a passwordless sign-in code for tokens."""

    email: str
    code: str
    device: DeviceInfo = field(default_factory=DeviceInfo)


@dataclass(frozen=True)
class VerifyTwoFactorCommand:
    """Exchange a second-factor code for tokens, after a password login."""

    email: str
    code: str
    device: DeviceInfo = field(default_factory=DeviceInfo)


@dataclass(frozen=True)
class SetTwoFactorCommand:
    user_uuid: str
    enabled: bool


@dataclass(frozen=True)
class RefreshTokenCommand:
    refresh_token: str


@dataclass(frozen=True)
class LogoutCommand:
    refresh_token: str
    access_token: str


@dataclass(frozen=True)
class SendActivationOtpCommand:
    user_uuid: str


@dataclass(frozen=True)
class ActivateAccountCommand:
    """Activate a pending account and sign the user in.

    Carries ``email`` rather than a uuid because the caller has no token yet:
    activation is the user's first authenticated moment, not something that
    happens after signing in.
    """

    email: str
    code: str
    device: DeviceInfo = field(default_factory=DeviceInfo)
