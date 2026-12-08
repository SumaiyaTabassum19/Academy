import uuid_utils
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index, Integer,
    Numeric, String, Text, UniqueConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class RDServiceRequestModel(BaseModelMixin, Base):
    __tablename__ = "rd_service_requests"

    __table_args__ = (
        CheckConstraint(
            "status IN ('received','reviewing','contacted','quoted',"
            "'in_progress','completed','rejected')",
            name="ck_rd_service_request_status",
        ),
        Index("ix_rd_service_requests_status_created", "status", "created_at"),
        Index("ix_rd_service_requests_email", "email"),
        Index("ix_rd_service_requests_service_slug", "service_slug"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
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
    phone: Mapped[str | None] = mapped_column(String(32))
    audience_type: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="individual"
    )
    organization: Mapped[str | None] = mapped_column(String(200))
    service_slug: Mapped[str] = mapped_column(String(80), nullable=False)
    project_title: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    budget: Mapped[str | None] = mapped_column(String(40))
    timeline: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="received"
    )
    admin_note: Mapped[str | None] = mapped_column(Text)
    updated_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL")
    )
    status_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    attachments: Mapped[list] = mapped_column(
        JSONB, nullable=False, server_default="[]"
    )


class RDServiceTrackingTokenModel(Base):
    __tablename__ = "rd_service_tracking_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    request_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_requests.id", ondelete="CASCADE"),
        nullable=False, unique=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_rd_service_tracking_request_id", "request_id"),
    )


class RDServiceQuotationModel(Base):
    __tablename__ = "rd_service_quotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    request_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_requests.id", ondelete="RESTRICT"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    advance_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    final_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, server_default="BDT"
    )
    validity_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms: Mapped[str | None] = mapped_column(Text)
    proposal_scope: Mapped[str | None] = mapped_column(Text)
    estimated_duration: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="draft"
    )
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("request_id", "version", name="uq_rd_quotation_request_version"),
        CheckConstraint("total_amount >= 0", name="ck_rd_quotation_total_positive"),
        CheckConstraint(
            "advance_amount >= 0 AND advance_amount <= total_amount",
            name="ck_rd_quotation_advance_valid"
        ),
        CheckConstraint(
            "final_amount >= 0 AND final_amount = total_amount - advance_amount",
            name="ck_rd_quotation_final_valid"
        ),
        CheckConstraint(
            "status IN ('draft','sent','accepted','rejected','expired','cancelled')",
            name="ck_rd_quotation_status"
        ),
        Index("ix_rd_quotations_request_id", "request_id"),
    )


class RDServicePaymentModel(Base):
    __tablename__ = "rd_service_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    quotation_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_quotations.id", ondelete="RESTRICT"), nullable=False
    )
    payment_stage: Mapped[str] = mapped_column(String(10), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, server_default="BDT"
    )
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    payment_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pending"
    )
    merchant_ref: Mapped[str | None] = mapped_column(String(100), unique=True)
    provider_transaction_id: Mapped[str | None] = mapped_column(
        String(150), unique=True
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("quotation_id", "payment_stage", name="uq_rd_payment_quotation_stage"),
        CheckConstraint("payment_stage IN ('advance','final')", name="ck_rd_payment_stage"),
        CheckConstraint("amount > 0", name="ck_rd_payment_amount_positive"),
        CheckConstraint("provider IN ('sslcommerz','manual')", name="ck_rd_payment_provider"),
        CheckConstraint(
            "payment_status IN ('pending','initiated','succeeded','failed','rejected','refunded')",
            name="ck_rd_payment_status"
        ),
        Index("ix_rd_payments_quotation_id", "quotation_id"),
    )


class RDServicePaymentProofModel(Base):
    __tablename__ = "rd_service_payment_proofs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    rd_service_payment_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_payments.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_number: Mapped[str | None] = mapped_column(String(150))
    sender_name: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="submitted")
    verified_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("size_bytes > 0", name="ck_rd_payment_proof_size_positive"),
        CheckConstraint(
            "status IN ('submitted','verified','rejected')",
            name="ck_rd_payment_proof_status"
        ),
        Index("ix_rd_payment_proofs_payment_id", "rd_service_payment_id"),
    )


class RDServiceProjectModel(Base):
    __tablename__ = "rd_service_projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    request_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_requests.id", ondelete="RESTRICT"),
        nullable=False, unique=True
    )
    quotation_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_quotations.id", ondelete="RESTRICT"),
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
            name="ck_rd_project_status"
        ),
        Index("ix_rd_projects_status", "status"),
    )


class RDServiceMilestoneModel(Base):
    __tablename__ = "rd_service_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7()
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("rd_service_projects.id", ondelete="CASCADE"), nullable=False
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
        UniqueConstraint("project_id", "sequence", name="uq_rd_milestone_project_sequence"),
        CheckConstraint(
            "status IN ('pending','in_progress','completed','blocked')",
            name="ck_rd_milestone_status"
        ),
        Index("ix_rd_milestones_project_id", "project_id"),
    )
