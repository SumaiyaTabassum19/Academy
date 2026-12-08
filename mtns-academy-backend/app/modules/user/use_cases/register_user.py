
from app.core.event_bus import IEventBus
from app.core.hasher import get_password_hash
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.user.cqrs.command import RegisterUserCommand
from app.modules.user.cqrs.result import RegisterUserResult
from app.modules.user.domain.entities import User
from app.modules.user.domain.events import UserRegisteredEvent
from app.modules.user.domain.exception import (
    InvalidPhoneNumberError,
    PasswordsDoNotMatchError,
    UserAlreadyExistsError,
    WeakPasswordError,
)
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber, PlainPassword


class RegisterUserUseCase:
    def __init__(
        self,
        user_repo: IUserRepository,
        event_bus: IEventBus,
        rbac_repo: IRbacRepository | None = None,
    ):
        self.user_repo = user_repo
        self.event_bus = event_bus
        self.rbac_repo = rbac_repo

    async def execute(self, command: RegisterUserCommand) -> RegisterUserResult:
        if command.password != command.password2:
            raise PasswordsDoNotMatchError("Passwords do not match.")

        try:
            PlainPassword(command.password)
        except ValueError as e:
            raise WeakPasswordError(str(e)) from e

        try:
            phone_number_vo = PhoneNumber(command.phone_number)
        except ValueError as e:
            raise InvalidPhoneNumberError(str(e)) from e

        email_vo = Email(command.email)

        if await self.user_repo.get_by_email(email_vo):
            raise UserAlreadyExistsError("Email already exists.")

        if await self.user_repo.get_by_username(command.username):
            raise UserAlreadyExistsError("Username already exists.")

        if await self.user_repo.get_by_phone_number(phone_number_vo.value):
            raise UserAlreadyExistsError("Phone number already exists.")

        hashed_pw = HashedPassword(get_password_hash(command.password))

        new_user = User(
            email=email_vo,
            hashed_password=hashed_pw,
            username=command.username,
            phone_number=phone_number_vo,
            whatsapp_opt_in=command.whatsapp_opt_in,
            phone_number_verified=False,
            first_name=command.first_name,
            last_name=command.last_name,
        )

        saved_user = await self.user_repo.create(new_user)

        # Public registration creates a student account.
        # The RBAC repository uses the same request DB session.
        if self.rbac_repo is not None:
            student_role = await self.rbac_repo.get_role_by_name("student")

            if student_role is None or student_role.id is None:
                raise RuntimeError(
                    "The student role is missing. Run the application seed process before registration."
                )

            if saved_user.id is None:
                raise RuntimeError("Could not assign student role: registered user has no database ID.")

            await self.rbac_repo.assign_role_to_user(
                user_id=saved_user.id,
                role_id=student_role.id,
            )

        event = UserRegisteredEvent(
            email=email_vo,
            username=command.username,
            phone_number=phone_number_vo,
            first_name=command.first_name,
            last_name=command.last_name,
        )
        await self.event_bus.publish(event)

        return RegisterUserResult(user=saved_user)
