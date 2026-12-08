import logging

from app.core.cache import ICacheService
from app.core.email import send_otp_email
from app.core.event_bus import IEventBus
from app.modules.auth.cqrs.command import RequestLoginOtpCommand
from app.modules.auth.cqrs.result import RequestLoginOtpResult
from app.modules.auth.domain.events import LoginOtpRequestedEvent
from app.modules.otp.cqrs.command import GenerateOtpCommand
from app.modules.otp.domain.interfaces import IOtpRepository
from app.modules.otp.domain.value_objects import OTP_EXPIRY_SECONDS, OtpType
from app.modules.otp.use_cases.generate_otp import GenerateOtpUseCase
from app.modules.user.domain.entities import UserStatus
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.domain.value_objects import Email

logger = logging.getLogger(__name__)


class RequestLoginOtpUseCase:
    """Email a passwordless sign-in code.

    Always reports success. Telling a caller whether an address is registered,
    suspended, or unverified would turn this endpoint into an account
    enumeration oracle, and it is reachable without any credential.
    """

    def __init__(
        self, user_repo: IUserRepository, otp_repo: IOtpRepository, cache: ICacheService, event_bus: IEventBus
    ):
        self._user_repo = user_repo
        self._otp_repo = otp_repo
        self._cache = cache
        self._event_bus = event_bus

    async def execute(self, command: RequestLoginOtpCommand) -> RequestLoginOtpResult:
        user = await self._user_repo.get_by_email(Email(command.email))

        if user is None or user.status in (UserStatus.SUSPENDED, UserStatus.INACTIVE):
            return RequestLoginOtpResult()

        # A user who turned on two-factor has asked for password + code. Handing
        # them a passwordless code would be strictly weaker than what they chose,
        # so this path is closed for them - silently, to avoid disclosing that
        # the account has 2FA enabled.
        if user.two_factor_enabled:
            return RequestLoginOtpResult()

        generate = GenerateOtpUseCase(otp_repo=self._otp_repo, cache=self._cache, event_bus=self._event_bus)
        result = await generate.execute(GenerateOtpCommand(user_uuid=str(user.uuid), otp_type=OtpType.LOGIN))

        expiry_minutes = OTP_EXPIRY_SECONDS[OtpType.LOGIN] // 60
        try:
            await send_otp_email(command.email, result.code, expiry_minutes=expiry_minutes)
        except Exception:
            logger.exception("Failed to send login OTP email to %s", command.email)

        await self._event_bus.publish(LoginOtpRequestedEvent(user_uuid=str(user.uuid), email=command.email))
        return RequestLoginOtpResult()
