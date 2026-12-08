from app.modules.announcement.domain.entities import Announcement, AnnouncementScope, AnnouncementStatus
from app.modules.announcement.infrastructure.persistence.models import AnnouncementModel


def map_to_domain(orm: AnnouncementModel) -> Announcement:
    return Announcement(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        title=orm.title,
        body=orm.body,
        scope=AnnouncementScope(orm.scope),
        course_id=orm.course_id,
        announcer_id=orm.announcer_id,
        status=AnnouncementStatus(orm.status),
        published_at=orm.published_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_to_persistence(entity: Announcement) -> AnnouncementModel:
    return AnnouncementModel(
        id=entity.id,
        uuid=entity.uuid,
        title=entity.title,
        body=entity.body,
        scope=entity.scope.value,
        course_id=entity.course_id,
        announcer_id=entity.announcer_id,
        status=entity.status.value,
        published_at=entity.published_at,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
