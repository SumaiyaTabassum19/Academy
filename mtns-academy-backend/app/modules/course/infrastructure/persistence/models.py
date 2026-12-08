from datetime import datetime
from decimal import Decimal

import uuid_utils
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, BaseModelMixin
from app.modules.course_category.infrastructure.persistence.models import CourseCategoryModel

JsonDict = dict[str, object]

course_category_map = Table(
    "course_category_map",
    Base.metadata,
    Column("course_id", Integer, ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", Integer, ForeignKey("course_categories.id", ondelete="CASCADE"), primary_key=True),
)


class CourseModel(BaseModelMixin, Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str] = mapped_column(String(300), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    instructor: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    teaching_assistant: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    content: Mapped[JsonDict | None] = mapped_column(JSONB, nullable=True)
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True)
    demo_video_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    instructor_revenue_share: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, server_default="70.00", default=Decimal("70.00")
    )
    meta: Mapped[JsonDict | None] = mapped_column(JSONB, nullable=True)

    categories: Mapped[list[CourseCategoryModel]] = relationship(
        "CourseCategoryModel", secondary=course_category_map, lazy="joined"
    )


class CoursePriceModel(BaseModelMixin, Base):
    __tablename__ = "course_prices"
    __table_args__ = (
        Index("ix_course_prices_course_id", "course_id"),
        # At most one active price per course. Enforced here rather than only in
        # the use case, because two concurrent writes would otherwise both pass
        # an application-level check.
        Index(
            "uq_course_prices_active",
            "course_id",
            unique=True,
            postgresql_where=text("is_active AND deleted_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="BDT", default="BDT")
    # NUMERIC, never FLOAT: binary floating point cannot represent 0.10 exactly.
    actual_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    vat_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, server_default="0", default=Decimal("0")
    )
    tax_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, server_default="0", default=Decimal("0")
    )
    service_charge: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, server_default="0", default=Decimal("0")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true", default=True)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class CourseInstructorAssignmentModel(BaseModelMixin, Base):
    __tablename__ = "course_instructors"

    id: Mapped[int] = mapped_column(primary_key=True)

    course_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
    )

    instructor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    assigned_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "course_id",
            "instructor_id",
            name="uq_course_instructors_course_instructor",
        ),
        Index(
            "ix_course_instructors_instructor_id",
            "instructor_id",
        ),
    )


class CourseTeachingAssistantAssignmentModel(BaseModelMixin, Base):
    __tablename__ = "course_teaching_assistants"

    id: Mapped[int] = mapped_column(primary_key=True)

    course_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
    )

    teaching_assistant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    assigned_by: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "course_id",
            "teaching_assistant_id",
            name="uq_course_tas_course_ta",
        ),
        Index(
            "ix_course_tas_teaching_assistant_id",
            "teaching_assistant_id",
        ),
    )
