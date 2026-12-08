import uuid_utils
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index, Integer,
    Numeric, String, Text, UniqueConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.it_services.infrastructure.persistence.models import Base


class ITServiceTrackingTokenModel(Base):
    __tablename__ = "it_service_tracking_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[object] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7())
    request_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_requests.id", ondelete="CASCADE"),
        nullable=False, unique=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_it_service_tracking_tokens_request_id", "request_id"),
    )


class ITServiceQuotationModel(Base):
    __tablename__ = "it_service_quotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[object] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7())
    request_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_requests.id", ondelete="RESTRICT"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    advance_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    final_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="BDT")
    validity_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("request_id", "version", name="uq_it_service_quotation_request_version"),
        CheckConstraint("total_amount >= 0", name="ck_it_service_quotation_total_positive"),
        CheckConstraint("advance_amount >= 0 AND advance_amount <= total_amount",
                        name="ck_it_service_quotation_advance_valid"),
        CheckConstraint("final_amount >= 0 AND final_amount = total_amount - advance_amount",
                        name="ck_it_service_quotation_final_valid"),
        CheckConstraint("status IN ('draft','sent','accepted','rejected','expired','cancelled')",
                        name="ck_it_service_quotation_status"),
        Index("ix_it_service_quotations_request_id", "request_id"),
        Index("ix_it_service_quotations_status", "status"),
    )


class ITServicePaymentModel(Base):
    __tablename__ = "it_service_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[object] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7())
    quotation_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_quotations.id", ondelete="RESTRICT"), nullable=False
    )
    payment_stage: Mapped[str] = mapped_column(String(10), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="BDT")
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    merchant_ref: Mapped[str | None] = mapped_column(String(100), unique=True)
    provider_transaction_id: Mapped[str | None] = mapped_column(String(150), unique=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("quotation_id", "payment_stage", name="uq_it_service_payment_quotation_stage"),
        CheckConstraint("payment_stage IN ('advance','final')", name="ck_it_service_payment_stage"),
        CheckConstraint("amount > 0", name="ck_it_service_payment_amount_positive"),
        CheckConstraint("provider IN ('sslcommerz','manual')", name="ck_it_service_payment_provider"),
        CheckConstraint("payment_status IN ('pending','initiated','succeeded','failed','rejected','refunded')",
                        name="ck_it_service_payment_status"),
        Index("ix_it_service_payments_quotation_id", "quotation_id"),
        Index("ix_it_service_payments_status", "payment_status"),
    )


class ITServicePaymentProofModel(Base):
    __tablename__ = "it_service_payment_proofs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[object] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7, server_default=func.uuid_generate_v7())
    it_service_payment_id: Mapped[int] = mapped_column(
        ForeignKey("it_service_payments.id", ondelete="CASCADE"), nullable=False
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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("size_bytes > 0", name="ck_it_service_proof_size_positive"),
        CheckConstraint("status IN ('submitted','verified','rejected')", name="ck_it_service_proof_status"),
        Index("ix_it_service_payment_proofs_payment_id", "it_service_payment_id"),
    )