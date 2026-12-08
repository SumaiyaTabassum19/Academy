import uuid as uuid_lib

from app.modules.notification.domain.entities import Notification, NotificationChannel, NotificationStatus
from app.modules.notification.infrastructure.persistence.models import NotificationModel


def map_to_domain(orm: NotificationModel) -> Notification:
    return Notification(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        recipient_id=orm.recipient_id,
        channel=NotificationChannel(orm.channel),
        type=orm.type,
        title=orm.title,
        body=orm.body,
        payload=orm.payload or {},
        status=NotificationStatus(orm.status),
        attempt_count=orm.attempt_count,
        dedupe_key=orm.dedupe_key,
        sent_at=orm.sent_at,
        read_at=orm.read_at,
        failure_reason=orm.failure_reason,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_to_persistence(entity: Notification) -> NotificationModel:
    orm = NotificationModel(
        recipient_id=entity.recipient_id,
        channel=entity.channel.value,
        type=entity.type,
        title=entity.title,
        body=entity.body,
        payload=entity.payload,
        status=entity.status.value,
        attempt_count=entity.attempt_count,
        dedupe_key=entity.dedupe_key,
        sent_at=entity.sent_at,
        read_at=entity.read_at,
        failure_reason=entity.failure_reason,
    )
    if entity.id is not None:
        orm.id = entity.id
    if entity.uuid is not None:
        orm.uuid = uuid_lib.UUID(entity.uuid)
    return orm
