from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class CreateAnnouncementCommand:
    title: str
    body: str
    scope: str
    course_id: int | None = None
    announcer_id: int | None = None
    publish_at: datetime | None = None


@dataclass(frozen=True)
class UpdateAnnouncementCommand:
    uuid: str
    title: str | None = None
    body: str | None = None
    scope: str | None = None
    course_id: int | None = None
    publish_at: datetime | None = None


@dataclass(frozen=True)
class PublishAnnouncementCommand:
    uuid: str


@dataclass(frozen=True)
class DeleteAnnouncementCommand:
    uuid: str
