from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber
from app.modules.user.infrastructure.persistence.models import UserModel


def map_to_domain(orm_model: UserModel) -> User:
    return User(
        id=orm_model.id,
        uuid=str(orm_model.uuid) if orm_model.uuid else None,
        email=Email(orm_model.email),
        hashed_password=HashedPassword(orm_model.hashed_password),
        phone_number=PhoneNumber(orm_model.phone_number),
        whatsapp_opt_in=orm_model.whatsapp_opt_in,
        phone_number_verified=orm_model.phone_number_verified,
        username=orm_model.username,
        first_name=orm_model.first_name,
        last_name=orm_model.last_name,
        status=UserStatus(orm_model.status),
        is_superuser=orm_model.is_superuser,
        two_factor_enabled=orm_model.two_factor_enabled,
        created_at=orm_model.created_at,
        updated_at=orm_model.updated_at,
        deleted_at=orm_model.deleted_at,
    )


def map_to_persistence(entity: User) -> UserModel:
    return UserModel(
        id=entity.id,
        uuid=entity.uuid,
        email=entity.email.value,
        hashed_password=entity.hashed_password.value,
        phone_number=entity.phone_number.value,
        whatsapp_opt_in=entity.whatsapp_opt_in,
        phone_number_verified=entity.phone_number_verified,
        username=entity.username,
        first_name=entity.first_name,
        last_name=entity.last_name,
        status=entity.status.value if entity.status else "pending_verification",
        is_superuser=entity.is_superuser,
        two_factor_enabled=entity.two_factor_enabled,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
        deleted_at=entity.deleted_at,
    )
