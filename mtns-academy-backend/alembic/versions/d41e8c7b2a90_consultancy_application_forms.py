"""Add universal Consultancy application form fields.

Revision ID: d41e8c7b2a90
Revises: c93d7e4a1b20
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "d41e8c7b2a90"
down_revision = "c93d7e4a1b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "consultancy_services",
        sa.Column(
            "application_questions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "consultancy_requests",
        sa.Column(
            "question_snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "consultancy_requests",
        sa.Column(
            "application_answers",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.add_column(
        "consultancy_requests",
        sa.Column(
            "attachments",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )


def downgrade() -> None:
    op.drop_column("consultancy_requests", "attachments")
    op.drop_column("consultancy_requests", "application_answers")
    op.drop_column("consultancy_requests", "question_snapshot")
    op.drop_column("consultancy_services", "application_questions")
