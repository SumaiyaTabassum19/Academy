from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
import uuid_utils

from app.core.database import Base, BaseModelMixin


class CourseReviewModel(BaseModelMixin, Base):
    __tablename__ = "course_reviews"
    __table_args__ = (
        UniqueConstraint("course_id", "student_id", name="uq_course_reviews_course_student"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_course_reviews_rating_range"),
        Index("ix_course_reviews_course_id", "course_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7(),
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
