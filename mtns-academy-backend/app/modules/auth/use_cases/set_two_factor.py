from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.modules.auth.cqrs.command import SetTwoFactorCommand
from app.modules.auth.cqrs.result import SetTwoFactorResult
from app.modules.auth.domain.exception import UserNotFoundError
from app.modules.user.domain.events import UserUpdatedEvent
from app.modules.user.domain.interfaces import IUserRepository


class SetTwoFactorUseCase:
    """Turn email two-factor on or off for the calling user."""

    def __init__(self, user_repo: IUserRepository, cache: ICacheService, event_bus: IEventBus):
        self._user_repo = user_repo
        self._cache = cache
        self._event_bus = event_bus

    async def execute(self, command: SetTwoFactorCommand) -> SetTwoFactorResult:
        user = await self._user_repo.get_by_uuid(command.user_uuid)
        if user is None:
            raise UserNotFoundError("User not found.")

        user.two_factor_enabled = command.enabled
        await self._user_repo.update(user)

        # The credential cache carries two_factor_enabled, so a stale entry
        # would keep letting the user in without a second factor.
        await self._event_bus.publish(UserUpdatedEvent(user_uuid=str(user.uuid), email=user.email.value))

        return SetTwoFactorResult(two_factor_enabled=user.two_factor_enabled)
