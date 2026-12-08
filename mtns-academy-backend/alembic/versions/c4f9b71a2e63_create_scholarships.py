"""create scholarships table

Revision ID: c4f9b71a2e63
Revises: 87abb619407c
Create Date: 2026-11-16
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "c4f9b71a2e63"
down_revision: Union[str, Sequence[str], None] = "87abb619407c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "scholarships",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("uuid", postgresql.UUID(as_uuid=True), server_default=sa.text("uuid_generate_v7()"), nullable=False, unique=True),
        sa.Column("slug", sa.String(length=250), nullable=False, unique=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("provider", sa.String(length=300), nullable=False),
        sa.Column("country", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("funding_type", sa.String(length=150), nullable=False),
        sa.Column("opportunity_type", sa.String(length=150), nullable=False),
        sa.Column("degree_levels", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("eligible_nationalities", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("fields_of_study", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("deadline", sa.Date(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("benefits", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("eligibility", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("required_documents", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("application_steps", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("faqs", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("application_url", sa.String(length=1000), nullable=True),
        sa.Column("official_url", sa.String(length=1000), nullable=True),
        sa.Column("is_featured", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_published", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_scholarships_public", "scholarships", ["is_published", "deleted_at"])
    op.create_index("ix_scholarships_country", "scholarships", ["country"])
    op.create_index("ix_scholarships_opportunity_type", "scholarships", ["opportunity_type"])


def downgrade() -> None:
    op.drop_index("ix_scholarships_opportunity_type", table_name="scholarships")
    op.drop_index("ix_scholarships_country", table_name="scholarships")
    op.drop_index("ix_scholarships_public", table_name="scholarships")
    op.drop_table("scholarships")
