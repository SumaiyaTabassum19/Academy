from app.core.cache import ICacheService
from app.core.event_bus import IEventBus
from app.modules.user.domain.events import UserUpdatedEvent
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.domain.value_objects import PhoneNumber


class PhoneNumberAlreadyInUseError(Exception):
    """Raised when another account already owns the requested phone number."""


class UpdateProfileUseCase:
    """Update only the authenticated user's editable profile fields."""

    def __init__(
        self,
        user_repo: IUserRepository,
        cache: ICacheService,
        event_bus: IEventBus,
    ):
        self._user_repo = user_repo
        self._cache = cache
        self._event_bus = event_bus

    async def execute(self, user, changes: dict):
        if "first_name" in changes:
            user.first_name = changes["first_name"].strip() or None if changes["first_name"] is not None else None

        if "last_name" in changes:
            user.last_name = changes["last_name"].strip() or None if changes["last_name"] is not None else None

        if "phone_number" in changes:
            raw_phone = changes["phone_number"]
            if not raw_phone:
                raise ValueError("Phone number cannot be empty.")

            phone = PhoneNumber(raw_phone)
            existing = await self._user_repo.get_by_phone_number(phone.value)
            if existing is not None and existing.uuid != user.uuid:
                raise PhoneNumberAlreadyInUseError("This phone number is already linked to another account.")

            current_phone = (
                user.phone_number.value
                if hasattr(user.phone_number, "value")
                else str(user.phone_number)
            )

            if current_phone != phone.value:
                user.phone_number = phone
                user.phone_number_verified = False
                user.whatsapp_opt_in = False

        updated = await self._user_repo.update(user)

        await self._cache.delete(f"profile:{updated.uuid}")
        await self._event_bus.publish(
            UserUpdatedEvent(
                user_uuid=updated.uuid,
                email=updated.email.value,
            )
        )
        return updated
