import uuid_utils
from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class CourseQuestionReplyModel(BaseModelMixin, Base):
    __tablename__ = "course_question_replies"
    __table_args__ = (
        CheckConstraint(
            "email_status IN ('pending', 'sent', 'failed')",
            name="ck_course_question_replies_email_status",
        ),
        Index("ix_course_question_replies_question_created", "question_id", "created_at"),
        Index("ix_course_question_replies_email_status", "email_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    question_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("course_questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    staff_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    staff_name: Mapped[str] = mapped_column(String(201), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    email_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending"
    )
    email_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
