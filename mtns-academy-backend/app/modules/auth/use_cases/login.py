import logging

from app.core.cache import ICacheService
from app.core.email import send_otp_email
from app.core.event_bus import IEventBus
from app.core.hasher import get_password_hash, need_to_rehash, verify_password
from app.core.jwt import JWTService
from app.modules.auth.cqrs.command import LoginCommand
from app.modules.auth.cqrs.result import LoginResult, TokenIssueResult
from app.modules.auth.domain.events import TwoFactorChallengedEvent, UserLoggedInEvent
from app.modules.auth.domain.exception import AccountSuspendedError, InvalidCredentialsError
from app.modules.auth.use_cases.session_issuer import SessionIssuer
from app.modules.otp.cqrs.command import GenerateOtpCommand
from app.modules.otp.domain.interfaces import IOtpRepository
from app.modules.otp.domain.value_objects import OTP_EXPIRY_SECONDS, OtpType
from app.modules.otp.use_cases.generate_otp import GenerateOtpUseCase
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.domain.value_objects import Email, HashedPassword

logger = logging.getLogger(__name__)

CACHE_TTL = 300


class LoginUseCase:
    """Authenticate with email and password.

    Issues a token pair and a device session, unless the account has two-factor
    enabled — in which case it emits a challenge and issues nothing, and the
    caller must complete ``VerifyTwoFactorUseCase``.
    """

    def __init__(
        self,
        user_repo: IUserRepository,
        cache: ICacheService,
        jwt: JWTService,
        event_bus: IEventBus,
        session_repo: ISessionRepository,
        otp_repo: IOtpRepository,
    ):
        self._user_repo = user_repo
        self._cache = cache
        self._jwt = jwt
        self._event_bus = event_bus
        self._session_repo = session_repo
        self._otp_repo = otp_repo

    async def execute(self, command: LoginCommand) -> LoginResult:
        """Verify credentials, then issue tokens or demand a second factor.

        Raises:
            InvalidCredentialsError: Email not found or password mismatch.
            AccountSuspendedError: User account is suspended.
        """
        user = await self._get_user(command.email)

        if user.status == UserStatus.SUSPENDED:
            raise AccountSuspendedError("Account is suspended.")
        if user.status == UserStatus.INACTIVE:
            raise InvalidCredentialsError("Account is deactivated.")

        if not verify_password(command.password, user.hashed_password.value):
            raise InvalidCredentialsError("Invalid email or password.")

        if user.status == UserStatus.PENDING_VERIFICATION:
            raise InvalidCredentialsError(
                "Account verification required. Verify your account before signing in."
            )

        if need_to_rehash(user.hashed_password.value):
            user.hashed_password = HashedPassword(get_password_hash(command.password))
            await self._user_repo.update(user)

        await self._cache_login(command.email, user)

        if user.two_factor_enabled:
            await self._send_two_factor_code(str(user.uuid), command.email)
            await self._event_bus.publish(TwoFactorChallengedEvent(user_uuid=str(user.uuid), email=command.email))
            return LoginResult(two_factor_required=True)

        issuer = SessionIssuer(session_repo=self._session_repo, jwt=self._jwt, cache=self._cache)
        pair, session_uuid = await issuer.issue(user, command.device)

        await self._event_bus.publish(UserLoggedInEvent(user_uuid=str(user.uuid), email=command.email))

        return LoginResult(
            tokens=TokenIssueResult(
                access_token=pair.access_token, refresh_token=pair.refresh_token, session_uuid=session_uuid
            )
        )

    async def _get_user(self, email: str) -> User:
        """Resolve a user by email, checking the cache first.

        ``id`` is part of the cached payload because a session row needs it as
        a foreign key. Rehydrating without it would make every login inside the
        cache window fail on a NOT NULL violation.
        """
        cached = await self._cache.get(f"auth:credentials:{email}")
        if cached and cached.get("id") is not None:
            return User(
                id=cached["id"],
                uuid=cached.get("uuid"),
                email=Email(email),
                hashed_password=HashedPassword(cached["hashed_password"]),
                status=UserStatus(cached["status"]),
                username=cached.get("username", ""),
                two_factor_enabled=cached.get("two_factor_enabled", False),
            )
        email_vo = Email(email)
        user = await self._user_repo.get_by_email(email_vo)
        if not user:
            raise InvalidCredentialsError("Invalid email or password.")
        return user

    async def _cache_login(self, email: str, user: User) -> None:
        await self._cache.set(
            f"auth:credentials:{email}",
            {
                "id": user.id,
                "uuid": user.uuid,
                "hashed_password": user.hashed_password.value,
                "status": user.status.value,
                "username": user.username,
                "two_factor_enabled": user.two_factor_enabled,
            },
            CACHE_TTL,
        )

    async def _send_two_factor_code(self, user_uuid: str, email: str) -> None:
        """Email the second-factor code.

        Uses a dedicated OTP type so a two-factor code and a passwordless
        sign-in code can never be used in place of one another.
        """
        generate = GenerateOtpUseCase(otp_repo=self._otp_repo, cache=self._cache, event_bus=self._event_bus)
        result = await generate.execute(GenerateOtpCommand(user_uuid=user_uuid, otp_type=OtpType.TWO_FACTOR))

        expiry_minutes = OTP_EXPIRY_SECONDS[OtpType.TWO_FACTOR] // 60
        try:
            await send_otp_email(email, result.code, expiry_minutes=expiry_minutes)
        except Exception:
            logger.exception("Failed to send two-factor email to %s", email)
