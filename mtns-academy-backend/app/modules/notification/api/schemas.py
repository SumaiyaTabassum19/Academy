from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.notification.domain.entities import Notification
from app.modules.notification.use_cases.feed import FeedItem


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    channel: str
    type: str
    title: str
    body: str
    payload: dict[str, object]
    status: str
    read_at: datetime | None
    created_at: datetime | None

    @classmethod
    def from_entity(cls, notification: Notification) -> NotificationResponse:
        return cls(
            uuid=notification.uuid or "",
            channel=notification.channel.value,
            type=notification.type,
            title=notification.title,
            body=notification.body,
            payload=notification.payload,
            status=notification.status.value,
            read_at=notification.read_at,
            created_at=notification.created_at,
        )


NotificationListResponse = PaginatedResponse[NotificationResponse]


class UnreadCountResponse(BaseModel):
    unread: int = Field(description="How many notifications the caller has not read.")


class MarkReadResponse(BaseModel):
    updated: int = Field(description="How many notifications were marked read.")


class DispatchSweepResponse(BaseModel):
    examined: int
    delivered: int
    failed: int


class FeedItemResponse(BaseModel):
    source: str = Field(description='"notification" for a personal message, "announcement" for a broadcast.')
    uuid: str
    type: str
    title: str
    body: str
    payload: dict[str, object]
    created_at: datetime
    read_at: datetime | None = Field(
        default=None, description="Always absent for an announcement — broadcasts carry no per-user read state."
    )

    @classmethod
    def from_item(cls, item: FeedItem) -> FeedItemResponse:
        return cls(
            source=item.source,
            uuid=item.uuid,
            type=item.type,
            title=item.title,
            body=item.body,
            payload=item.payload,
            created_at=item.created_at,
            read_at=item.read_at,
        )


FeedListResponse = PaginatedResponse[FeedItemResponse]
