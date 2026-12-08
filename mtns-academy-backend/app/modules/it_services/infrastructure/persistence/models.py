import uuid_utils
from datetime import datetime
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class ITServiceRequestModel(BaseModelMixin, Base):
    __tablename__ = "it_service_requests"

    __table_args__ = (
        CheckConstraint(
            "status IN ('received', 'reviewing', 'contacted', 'quoted', "
            "'in_progress', 'completed', 'rejected')",
            name="ck_it_service_request_status",
        ),
        Index("ix_it_service_requests_status_created", "status", "created_at"),
        Index("ix_it_service_requests_service_slug", "service_slug"),
        Index("ix_it_service_requests_email", "email"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    confirmation_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmation_channel: Mapped[str | None] = mapped_column(String(20), nullable=True)
    verification_email_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_email_channel: Mapped[str | None] = mapped_column(String(20), nullable=True)
    communication_history: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    service_slug: Mapped[str] = mapped_column(String(80), nullable=False)
    project_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    budget: Mapped[str | None] = mapped_column(String(40), nullable=True)
    timeline: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="received"
    )
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attachments: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default="[]"
    )

class ITServiceProjectModel(Base):
    __tablename__ = "it_service_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    request_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_requests.id", ondelete="RESTRICT"),
        nullable=False, unique=True
    )
    quotation_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_quotations.id", ondelete="RESTRICT"),
        nullable=False, unique=True
    )
    project_code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="active"
    )
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    target_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    project_manager_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    internal_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('active','on_hold','completed','cancelled')",
            name="ck_it_project_status"
        ),
        Index("ix_it_projects_status", "status"),
    )


class ITServiceMilestoneModel(Base):
    __tablename__ = "it_service_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_projects.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pending"
    )
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deliverable_storage_key: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "project_id", "sequence",
            name="uq_it_milestone_project_sequence"
        ),
        CheckConstraint(
            "status IN ('pending','in_progress','completed','blocked')",
            name="ck_it_milestone_status"
        ),
        Index("ix_it_milestones_project_id", "project_id"),
    )
