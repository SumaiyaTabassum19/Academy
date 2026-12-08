from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope, AnnouncementStatus


class CreateAnnouncementRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1)
    scope: AnnouncementScope
    course_id: int | None = Field(default=None)
    announcer_id: int | None = Field(default=None)
    publish_at: datetime | None = Field(default=None)


class UpdateAnnouncementRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    body: str | None = Field(default=None, min_length=1)
    scope: AnnouncementScope | None = Field(default=None)
    course_id: int | None = Field(default=None)
    publish_at: datetime | None = Field(default=None)


class AnnouncementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    title: str
    body: str
    scope: AnnouncementScope
    course_id: int | None
    announcer_id: int | None
    status: AnnouncementStatus
    published_at: datetime | None
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, announcement: Announcement) -> AnnouncementResponse:
        return cls(
            uuid=announcement.uuid or "",
            title=announcement.title,
            body=announcement.body,
            scope=announcement.scope,
            course_id=announcement.course_id,
            announcer_id=announcement.announcer_id,
            status=announcement.status,
            published_at=announcement.published_at,
            created_at=announcement.created_at,
            updated_at=announcement.updated_at,
        )


AnnouncementListResponse = PaginatedResponse[AnnouncementResponse]
