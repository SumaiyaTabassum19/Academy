from dataclasses import dataclass

from app.core.pagination import Page
from app.modules.announcement.domain.entities import Announcement


@dataclass(frozen=True)
class AnnouncementResult:
    announcement: Announcement


@dataclass(frozen=True)
class ListAnnouncementsResult:
    page: Page[Announcement]
