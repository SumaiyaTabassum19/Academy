from datetime import datetime
from decimal import Decimal
from uuid import UUID

import uuid_utils
from sqlalchemy import (
    BigInteger,
    DateTime,
    Boolean,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class CourseVideoAssetModel(BaseModelMixin, Base):
    __tablename__ = "course_video_assets"
    __table_args__ = (
        Index(
            "ix_course_video_assets_course_lesson",
            "course_id",
            "lesson_key",
        ),
        Index(
            "ix_course_video_assets_status",
            "status",
        ),
        Index(
            "uq_course_video_assets_active_lesson",
            "course_id",
            "lesson_key",
            unique=True,
            postgresql_where=text("is_active AND deleted_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    course_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
    )
    lesson_key: Mapped[str] = mapped_column(String(160), nullable=False)

    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    source_key: Mapped[str] = mapped_column(String(1000), nullable=False)
    hls_key: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    content_type: Mapped[str | None] = mapped_column(String(150), nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    duration_seconds: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="uploaded",
        server_default="uploaded",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    uploaded_by_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)