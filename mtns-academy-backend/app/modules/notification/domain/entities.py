from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

JsonDict = dict[str, object]


class NotificationChannel(StrEnum):
    IN_APP = "in_app"
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"


class NotificationStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    READ = "read"


@dataclass
class Notification:
    """One message to one person on one channel.

    Written in the same transaction as whatever triggered it, so a crash between
    the trigger and the send cannot lose it. Delivery happens afterwards.
    """

    recipient_id: int
    channel: NotificationChannel
    type: str
    title: str
    id: int | None = None
    uuid: str | None = None
    body: str = ""
    payload: JsonDict = field(default_factory=dict)
    status: NotificationStatus = NotificationStatus.PENDING
    attempt_count: int = 0
    dedupe_key: str | None = None
    sent_at: datetime | None = None
    read_at: datetime | None = None
    failure_reason: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def mark_sent(self) -> None:
        self.status = NotificationStatus.SENT
        self.sent_at = datetime.now(UTC)
        self.failure_reason = None

    def mark_failed(self, reason: str) -> None:
        self.status = NotificationStatus.FAILED
        self.attempt_count += 1
        self.failure_reason = reason[:500]

    def mark_read(self) -> None:
        self.status = NotificationStatus.READ
        self.read_at = datetime.now(UTC)
