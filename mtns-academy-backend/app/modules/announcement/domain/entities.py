from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from app.modules.announcement.domain.exceptions import AnnouncementAlreadyPublishedError, AnnouncementInvalidScopeError


class AnnouncementScope(StrEnum):
    GLOBAL = "global"
    COURSE_ONLY = "course_only"
    STUDENT_DASHBOARD = "student_dashboard"
    ADMIN_DASHBOARD = "admin_dashboard"


class AnnouncementStatus(StrEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"


@dataclass
class Announcement:
    title: str
    body: str
    scope: AnnouncementScope
    id: int | None = None
    uuid: str | None = None
    course_id: int | None = None
    announcer_id: int | None = None
    status: AnnouncementStatus = AnnouncementStatus.DRAFT
    published_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def validate_scope(self) -> None:
        if self.scope == AnnouncementScope.COURSE_ONLY and self.course_id is None:
            raise AnnouncementInvalidScopeError("course_id is required when scope is COURSE_ONLY.")

    def publish(self) -> None:
        if self.status == AnnouncementStatus.PUBLISHED:
            raise AnnouncementAlreadyPublishedError("Announcement is already published.")
        self.status = AnnouncementStatus.PUBLISHED
        if not self.published_at:
            self.published_at = datetime.now(UTC)

    def schedule(self, at: datetime) -> None:
        self.status = AnnouncementStatus.SCHEDULED
        self.published_at = at
