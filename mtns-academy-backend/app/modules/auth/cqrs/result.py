from dataclasses import dataclass

from app.modules.user.domain.entities import User


@dataclass(frozen=True)
class TokenIssueResult:
    """Tokens for a newly signed-in device.

    ``session_uuid`` is the session these tokens belong to. It is not returned
    over HTTP — the API computes ``is_current`` server-side instead — but tests
    and callers inside the process use it.
    """

    access_token: str
    refresh_token: str
    session_uuid: str
    token_type: str = "bearer"


@dataclass(frozen=True)
class LoginResult:
    """Outcome of a password login.

    When the account has two-factor enabled no tokens are issued; the caller
    must present a code to ``/auth/2fa/verify`` instead.
    """

    tokens: TokenIssueResult | None = None
    two_factor_required: bool = False


@dataclass(frozen=True)
class RequestLoginOtpResult:
    message: str = "If the account exists, a sign-in code has been sent."


@dataclass(frozen=True)
class SetTwoFactorResult:
    two_factor_enabled: bool


@dataclass(frozen=True)
class RefreshTokenResult:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


@dataclass(frozen=True)
class LogoutResult:
    message: str = "Logged out successfully."


@dataclass(frozen=True)
class UserProfileResult:
    user: User


@dataclass(frozen=True)
class SendActivationOtpResult:
    message: str = "Activation OTP sent to your email."


@dataclass(frozen=True)
class ActivateAccountResult:
    tokens: TokenIssueResult
    message: str = "Account activated successfully."
