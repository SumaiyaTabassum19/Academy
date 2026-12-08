import uuid as uuid_lib

from app.modules.session.domain.entities import UserSession
from app.modules.session.infrastructure.persistence.models import UserSessionModel


def map_session_to_domain(orm: UserSessionModel) -> UserSession:
    return UserSession(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        user_id=orm.user_id,
        refresh_jti=orm.refresh_jti,
        previous_refresh_jti=orm.previous_refresh_jti,
        rotated_at=orm.rotated_at,
        device_label=orm.device_label,
        user_agent=orm.user_agent,
        ip_address=orm.ip_address,
        last_active_at=orm.last_active_at,
        expires_at=orm.expires_at,
        revoked_at=orm.revoked_at,
        revoked_reason=orm.revoked_reason,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_session_to_persistence(entity: UserSession) -> UserSessionModel:
    orm = UserSessionModel(
        user_id=entity.user_id,
        refresh_jti=entity.refresh_jti,
        previous_refresh_jti=entity.previous_refresh_jti,
        rotated_at=entity.rotated_at,
        device_label=entity.device_label,
        user_agent=entity.user_agent,
        ip_address=entity.ip_address,
        expires_at=entity.expires_at,
        revoked_at=entity.revoked_at,
        revoked_reason=entity.revoked_reason,
    )
    if entity.id is not None:
        orm.id = entity.id
    if entity.uuid is not None:
        orm.uuid = uuid_lib.UUID(entity.uuid)
    if entity.last_active_at is not None:
        orm.last_active_at = entity.last_active_at
    return orm
