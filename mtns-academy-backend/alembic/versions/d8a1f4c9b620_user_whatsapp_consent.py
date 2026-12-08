from alembic import op
import sqlalchemy as sa

revision = "d8a1f4c9b620"
down_revision = "c7d9e2a4f610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "whatsapp_opt_in",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "whatsapp_opt_in")
