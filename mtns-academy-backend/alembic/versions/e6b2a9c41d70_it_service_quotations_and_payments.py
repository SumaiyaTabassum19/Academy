"""Add IT Services quotation, guest tracking and payment-stage tables.

Revision ID: e6b2a9c41d70
Revises: a81f9c2d6e40
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e6b2a9c41d70"
down_revision = "a81f9c2d6e40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "it_service_tracking_tokens",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("uuid", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v7()")),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("it_service_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("request_id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_it_service_tracking_tokens_request_id", "it_service_tracking_tokens", ["request_id"])

    op.create_table(
        "it_service_quotations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("uuid", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v7()")),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("it_service_requests.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("advance_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("final_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="BDT"),
        sa.Column("validity_date", sa.DateTime(timezone=True)),
        sa.Column("terms", sa.Text()),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("accepted_at", sa.DateTime(timezone=True)),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("request_id", "version", name="uq_it_service_quotation_request_version"),
        sa.CheckConstraint("total_amount > 0", name="ck_it_service_quotation_total_positive"),
        sa.CheckConstraint("advance_amount > 0 AND advance_amount <= total_amount", name="ck_it_service_quotation_advance_valid"),
        sa.CheckConstraint("final_amount >= 0 AND final_amount = total_amount - advance_amount", name="ck_it_service_quotation_final_valid"),
        sa.CheckConstraint("status IN ('draft','sent','accepted','rejected','expired','cancelled')", name="ck_it_service_quotation_status"),
    )
    op.create_index("ix_it_service_quotations_request_id", "it_service_quotations", ["request_id"])
    op.create_index("ix_it_service_quotations_status", "it_service_quotations", ["status"])

    op.create_table(
        "it_service_payments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("uuid", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v7()")),
        sa.Column("quotation_id", sa.Integer(), sa.ForeignKey("it_service_quotations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payment_stage", sa.String(10), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="BDT"),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("payment_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("merchant_ref", sa.String(100)),
        sa.Column("provider_transaction_id", sa.String(150)),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.UniqueConstraint("quotation_id", "payment_stage", name="uq_it_service_payment_quotation_stage"),
        sa.UniqueConstraint("merchant_ref"),
        sa.UniqueConstraint("provider_transaction_id"),
        sa.CheckConstraint("payment_stage IN ('advance','final')", name="ck_it_service_payment_stage"),
        sa.CheckConstraint("amount > 0", name="ck_it_service_payment_amount_positive"),
        sa.CheckConstraint("provider IN ('sslcommerz','manual')", name="ck_it_service_payment_provider"),
        sa.CheckConstraint("payment_status IN ('pending','initiated','succeeded','failed','rejected','refunded')", name="ck_it_service_payment_status"),
    )
    op.create_index("ix_it_service_payments_quotation_id", "it_service_payments", ["quotation_id"])
    op.create_index("ix_it_service_payments_status", "it_service_payments", ["payment_status"])

    op.create_table(
        "it_service_payment_proofs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("uuid", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v7()")),
        sa.Column("it_service_payment_id", sa.Integer(), sa.ForeignKey("it_service_payments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("reference_number", sa.String(150)),
        sa.Column("sender_name", sa.String(160)),
        sa.Column("status", sa.String(20), nullable=False, server_default="submitted"),
        sa.Column("verified_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("rejection_reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.CheckConstraint("size_bytes > 0", name="ck_it_service_proof_size_positive"),
        sa.CheckConstraint("status IN ('submitted','verified','rejected')", name="ck_it_service_proof_status"),
    )
    op.create_index("ix_it_service_payment_proofs_payment_id", "it_service_payment_proofs", ["it_service_payment_id"])


def downgrade() -> None:
    op.drop_index("ix_it_service_payment_proofs_payment_id", table_name="it_service_payment_proofs")
    op.drop_table("it_service_payment_proofs")
    op.drop_index("ix_it_service_payments_status", table_name="it_service_payments")
    op.drop_index("ix_it_service_payments_quotation_id", table_name="it_service_payments")
    op.drop_table("it_service_payments")
    op.drop_index("ix_it_service_quotations_status", table_name="it_service_quotations")
    op.drop_index("ix_it_service_quotations_request_id", table_name="it_service_quotations")
    op.drop_table("it_service_quotations")
    op.drop_index("ix_it_service_tracking_tokens_request_id", table_name="it_service_tracking_tokens")
    op.drop_table("it_service_tracking_tokens")