from datetime import datetime
from decimal import Decimal

import uuid_utils

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


JsonList = list[str]


class InstructorProfileModel(BaseModelMixin, Base):
    __tablename__ = "instructor_profiles"

    __table_args__ = (
        CheckConstraint(
            "years_experience >= 0",
            name="ck_instructor_profiles_years_experience_non_negative",
        ),
        Index(
            "ix_instructor_profiles_public_listing",
            "is_published",
            "is_featured",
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

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    slug: Mapped[str] = mapped_column(
        String(180),
        unique=True,
        nullable=False,
    )

    professional_title: Mapped[str] = mapped_column(
        String(180),
        nullable=False,
    )

    bio: Mapped[str | None] = mapped_column(Text, nullable=True)

    photo_url: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    years_experience: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    current_position: Mapped[str | None] = mapped_column(
        String(180),
        nullable=True,
    )

    organization: Mapped[str | None] = mapped_column(
        String(180),
        nullable=True,
    )

    specializations: Mapped[JsonList] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    countries: Mapped[JsonList] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    universities: Mapped[JsonList] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    languages: Mapped[JsonList] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    is_featured: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    is_published: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
class ConsultancyServiceModel(BaseModelMixin, Base):
    __tablename__ = "consultancy_services"

    __table_args__ = (
        Index("ix_consultancy_services_active_sort", "is_active", "sort_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="General")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_fee: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0"),
        server_default=text("0")
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="BDT", server_default=text("'BDT'")
    )
    application_questions: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list,
        server_default=text("'[]'::jsonb")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )




class ConsultancyServiceAssignmentModel(Base):
    """Many-to-many assignment of Consultancy services to instructors."""

    __tablename__ = "consultancy_service_assignments"

    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "instructor_profile_id",
            name="uq_consultancy_service_instructor",
        ),
        Index(
            "ix_consultancy_service_assignments_instructor",
            "instructor_profile_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("consultancy_services.id", ondelete="CASCADE"),
        nullable=False,
    )
    instructor_profile_id: Mapped[int] = mapped_column(
        ForeignKey("instructor_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    assigned_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class ConsultancyRequestModel(BaseModelMixin, Base):
    __tablename__ = "consultancy_requests"

    __table_args__ = (
        CheckConstraint(
            "status IN ('submitted','reviewing','assigned','awaiting_student',"
            "'approved','awaiting_payment','in_progress','completed','rejected','cancelled')",
            name="ck_consultancy_requests_status",
        ),
        Index("ix_consultancy_requests_student_created", "student_id", "created_at"),
        Index("ix_consultancy_requests_status_created", "status", "created_at"),
        Index("ix_consultancy_requests_consultant", "assigned_consultant_profile_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    service_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("consultancy_services.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_consultant_profile_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("instructor_profiles.id", ondelete="SET NULL"), nullable=True
    )
    subject: Mapped[str] = mapped_column(String(240), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    target_country: Mapped[str | None] = mapped_column(String(120), nullable=True)
    target_university: Mapped[str | None] = mapped_column(String(180), nullable=True)
    preferred_timeline: Mapped[str | None] = mapped_column(String(120), nullable=True)
    question_snapshot: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list,
        server_default=text("'[]'::jsonb")
    )
    application_answers: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict,
        server_default=text("'{}'::jsonb")
    )
    attachments: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list,
        server_default=text("'[]'::jsonb")
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="submitted",
        server_default=text("'submitted'")
    )
    payment_type: Mapped[str] = mapped_column(
        String(10), nullable=False, default="free", server_default=text("'free'")
    )
    approved_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=0, server_default=text("0")
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="BDT", server_default=text("'BDT'")
    )
    payment_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="not_required",
        server_default=text("'not_required'")
    )
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_changed_at: Mapped[object | None] = mapped_column(DateTime(timezone=True),
        nullable=True, server_default=func.now()
    )
    history: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list,
        server_default=text("'[]'::jsonb")
    )
    updated_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )



class ConsultancyRequestMessageModel(Base):
    __tablename__ = "consultancy_request_messages"

    __table_args__ = (
        CheckConstraint(
            "sender_role IN ('student','staff')",
            name="ck_consultancy_request_messages_sender_role",
        ),
        Index(
            "ix_consultancy_request_messages_request_created",
            "request_id",
            "created_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("consultancy_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    sender_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    sender_role: Mapped[str] = mapped_column(String(12), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
