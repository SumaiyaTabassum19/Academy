from dataclasses import dataclass


@dataclass(frozen=True)
class AnnouncementCreatedEvent:
    announcement_uuid: str
    title: str
    scope: str


@dataclass(frozen=True)
class AnnouncementUpdatedEvent:
    announcement_uuid: str
    title: str


@dataclass(frozen=True)
class AnnouncementPublishedEvent:
    announcement_uuid: str
    title: str
