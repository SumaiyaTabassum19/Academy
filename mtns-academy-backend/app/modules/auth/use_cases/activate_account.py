from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.core.jwt import JWTService
from app.modules.auth.cqrs.command import ActivateAccountCommand
from app.modules.auth.cqrs.result import ActivateAccountResult, TokenIssueResult
from app.modules.auth.domain.events import UserLoggedInEvent
from app.modules.auth.domain.exception import AccountAlreadyActiveError, InvalidCredentialsError, UserNotFoundError
from app.modules.auth.use_cases.session_issuer import SessionIssuer
from app.modules.otp.cqrs.command import ValidateOtpCommand
from app.modules.otp.domain.exceptions import InvalidOtpError, OtpAlreadyUsedError, OtpExpiredError
from app.modules.otp.domain.interfaces import IOtpRepository
from app.modules.otp.domain.value_objects import OtpType
from app.modules.otp.use_cases.validate_otp import ValidateOtpUseCase
from app.modules.session.domain.interfaces import ISessionRepository
from app.modules.user.domain.entities import UserStatus
from app.modules.user.domain.events import UserUpdatedEvent
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.domain.value_objects import Email


class ActivateAccountUseCase:
    """Verify the activation code, activate the account, and sign the user in.

    Reachable without a token: activation is a new user's first authenticated
    moment, so requiring one would be circular. Verifying the emailed code is
    itself the proof of identity, and it issues tokens so signup and first
    sign-in are a single step.
    """

    def __init__(
        self,
        user_repo: IUserRepository,
        otp_repo: IOtpRepository,
        cache: ICacheService,
        event_bus: IEventBus,
        jwt: JWTService,
        session_repo: ISessionRepository,
    ):
        self._user_repo = user_repo
        self._otp_repo = otp_repo
        self._cache = cache
        self._event_bus = event_bus
        self._jwt = jwt
        self._session_repo = session_repo

    async def execute(self, command: ActivateAccountCommand) -> ActivateAccountResult:
        user = await self._user_repo.get_by_email(Email(command.email))
        if user is None:
            raise UserNotFoundError("User not found.")

        if user.status != UserStatus.PENDING_VERIFICATION:
            raise AccountAlreadyActiveError("Account is already active.")

        validate = ValidateOtpUseCase(otp_repo=self._otp_repo, cache=self._cache, event_bus=self._event_bus)
        try:
            await validate.execute(
                ValidateOtpCommand(user_uuid=str(user.uuid), otp_type=OtpType.EMAIL_VERIFY, code=command.code)
            )
        except (InvalidOtpError, OtpExpiredError, OtpAlreadyUsedError) as exc:
            raise InvalidCredentialsError("Invalid or expired code.") from exc

        user.verify()
        await self._user_repo.update(user)
        await self._event_bus.publish(UserUpdatedEvent(user_uuid=str(user.uuid), email=user.email.value))

        issuer = SessionIssuer(session_repo=self._session_repo, jwt=self._jwt, cache=self._cache)
        pair, session_uuid = await issuer.issue(user, command.device)
        await self._event_bus.publish(UserLoggedInEvent(user_uuid=str(user.uuid), email=user.email.value))

        return ActivateAccountResult(
            tokens=TokenIssueResult(
                access_token=pair.access_token, refresh_token=pair.refresh_token, session_uuid=session_uuid
            )
        )
