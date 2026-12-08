"""Add course_prices, the enrollment price snapshot, and instructor revenue share

Revision ID: 0013
Revises: 0012
Create Date: 2026-08-26

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "course_prices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uuid", sa.UUID(), server_default=sa.text("uuid_generate_v7()"), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), server_default="BDT", nullable=False),
        # NUMERIC, never FLOAT — binary floating point cannot represent 0.10.
        sa.Column("actual_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discount_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("vat_percent", sa.Numeric(precision=5, scale=2), server_default="0", nullable=False),
        sa.Column("tax_percent", sa.Numeric(precision=5, scale=2), server_default="0", nullable=False),
        sa.Column("service_charge", sa.Numeric(precision=12, scale=2), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uuid"),
        sa.CheckConstraint("actual_price >= 0", name="ck_course_prices_actual_non_negative"),
        sa.CheckConstraint(
            "discount_price IS NULL OR (discount_price >= 0 AND discount_price <= actual_price)",
            name="ck_course_prices_discount_within_actual",
        ),
    )
    op.create_index(op.f("ix_course_prices_course_id"), "course_prices", ["course_id"], unique=False)
    # At most one active price per course. Enforced in the database because two
    # concurrent writes would both pass an application-level check.
    op.create_index(
        "uq_course_prices_active",
        "course_prices",
        ["course_id"],
        unique=True,
        postgresql_where=sa.text("is_active AND deleted_at IS NULL"),
    )

    op.add_column(
        "courses",
        sa.Column("instructor_revenue_share", sa.Numeric(precision=5, scale=2), server_default="70.00", nullable=False),
    )

    # Snapshot of what the student was actually charged. Copies, not a join:
    # a later price change must never rewrite a completed sale.
    for column in (
        sa.Column("price_id", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("discount_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("vat_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("tax_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("service_charge_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    ):
        op.add_column("course_enrollments", column)

    # RESTRICT: a price row backing a sale can never be deleted out from under it.
    op.create_foreign_key(
        "fk_course_enrollments_price_id",
        "course_enrollments",
        "course_prices",
        ["price_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint("fk_course_enrollments_price_id", "course_enrollments", type_="foreignkey")
    for name in (
        "expires_at",
        "total_amount",
        "service_charge_amount",
        "tax_amount",
        "vat_amount",
        "discount_amount",
        "unit_price",
        "currency",
        "price_id",
    ):
        op.drop_column("course_enrollments", name)

    op.drop_column("courses", "instructor_revenue_share")
    op.drop_index("uq_course_prices_active", table_name="course_prices")
    op.drop_index(op.f("ix_course_prices_course_id"), table_name="course_prices")
    op.drop_table("course_prices")
