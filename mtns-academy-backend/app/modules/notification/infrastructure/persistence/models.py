from datetime import datetime

import uuid_utils
from sqlalchemy import DateTime, ForeignKey, Index, Integer, SmallInteger, String, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin

JsonDict = dict[str, object]


class NotificationModel(BaseModelMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        # Lets a producer say "at most one of these per recipient" — e.g. one
        # receipt per payment, however many times the event is replayed.
        UniqueConstraint("dedupe_key", name="uq_notifications_dedupe_key"),
        Index("ix_notifications_recipient_id", "recipient_id"),
        # Serves the unread badge, which every authenticated page polls.
        Index(
            "ix_notifications_unread", "recipient_id", postgresql_where=text("status <> 'read' AND deleted_at IS NULL")
        ),
        # Serves the dispatch sweep.
        Index("ix_notifications_pending", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    recipient_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    channel: Mapped[str] = mapped_column(String(10), nullable=False)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False, server_default="", default="")
    # Deep-link data for the in-app feed — a course uuid, a payment uuid, etc.
    payload: Mapped[JsonDict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending", default="pending")
    attempt_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="0", default=0)
    dedupe_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
