from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.core.jwt import JWTService
from app.modules.auth.cqrs.command import VerifyLoginOtpCommand, VerifyTwoFactorCommand
from app.modules.auth.cqrs.result import TokenIssueResult
from app.modules.auth.domain.events import UserLoggedInEvent
from app.modules.auth.domain.exception import AccountSuspendedError, InvalidCredentialsError
from app.modules.auth.use_cases.session_issuer import SessionIssuer
from app.modules.otp.cqrs.command import ValidateOtpCommand
from app.modules.otp.domain.exceptions import InvalidOtpError, OtpAlreadyUsedError, OtpExpiredError
from app.modules.otp.domain.interfaces import IOtpRepository
from app.modules.otp.domain.value_objects import OtpType
from app.modules.otp.use_cases.validate_otp import ValidateOtpUseCase
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.user.domain.entities import UserStatus
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.domain.value_objects import Email


class VerifyEmailOtpLoginUseCase:
    """Exchange an emailed code for tokens.

    Backs both passwordless sign-in and the second step of a two-factor
    password login. The two differ only in which OTP type they consume, so
    they share one implementation rather than two near-identical ones.
    """

    def __init__(
        self,
        user_repo: IUserRepository,
        otp_repo: IOtpRepository,
        cache: ICacheService,
        jwt: JWTService,
        event_bus: IEventBus,
        session_repo: ISessionRepository,
        otp_type: OtpType = OtpType.LOGIN,
    ):
        self._user_repo = user_repo
        self._otp_repo = otp_repo
        self._cache = cache
        self._jwt = jwt
        self._event_bus = event_bus
        self._session_repo = session_repo
        self._otp_type = otp_type

    async def execute(self, command: VerifyLoginOtpCommand | VerifyTwoFactorCommand) -> TokenIssueResult:
        user = await self._user_repo.get_by_email(Email(command.email))
        # A wrong address and a wrong code are reported identically, so a
        # failed attempt reveals nothing about whether the account exists.
        if user is None:
            raise InvalidCredentialsError("Invalid or expired code.")

        if user.status == UserStatus.SUSPENDED:
            raise AccountSuspendedError("Account is suspended.")
        if user.status == UserStatus.INACTIVE:
            raise InvalidCredentialsError("Account is deactivated.")
        if user.status == UserStatus.PENDING_VERIFICATION:
            raise InvalidCredentialsError("Account verification required.")

        validate = ValidateOtpUseCase(otp_repo=self._otp_repo, cache=self._cache, event_bus=self._event_bus)
        try:
            await validate.execute(
                ValidateOtpCommand(user_uuid=str(user.uuid), otp_type=self._otp_type, code=command.code)
            )
        except (InvalidOtpError, OtpExpiredError, OtpAlreadyUsedError) as exc:
            raise InvalidCredentialsError("Invalid or expired code.") from exc

        issuer = SessionIssuer(session_repo=self._session_repo, jwt=self._jwt, cache=self._cache)
        pair, session_uuid = await issuer.issue(user, command.device)

        await self._event_bus.publish(UserLoggedInEvent(user_uuid=str(user.uuid), email=command.email))

        return TokenIssueResult(
            access_token=pair.access_token, refresh_token=pair.refresh_token, session_uuid=session_uuid
        )
