"""Add multi-instructor Consultancy service assignments.

Revision ID: c93d7e4a1b20
Revises: c82f6a91d4e0
"""

from alembic import op
import sqlalchemy as sa

revision = "c93d7e4a1b20"
down_revision = "c82f6a91d4e0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consultancy_service_assignments",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("instructor_profile_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by_user_id", sa.Integer(), nullable=True),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["service_id"],
            ["consultancy_services.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["instructor_profile_id"],
            ["instructor_profiles.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by_user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint(
            "service_id",
            "instructor_profile_id",
            name="uq_consultancy_service_instructor",
        ),
    )
    op.create_index(
        "ix_consultancy_service_assignments_instructor",
        "consultancy_service_assignments",
        ["instructor_profile_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_consultancy_service_assignments_instructor",
        table_name="consultancy_service_assignments",
    )
    op.drop_table("consultancy_service_assignments")
