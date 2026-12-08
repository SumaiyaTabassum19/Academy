from alembic import op
import sqlalchemy as sa

revision = "c7d9e2a4f610"
down_revision = "f2c8a91d4b70"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "consultancy_services",
        sa.Column("default_fee", sa.Numeric(12, 2), nullable=False, server_default="0"),
    )
    op.add_column(
        "consultancy_services",
        sa.Column("currency", sa.String(3), nullable=False, server_default="BDT"),
    )


def downgrade() -> None:
    op.drop_column("consultancy_services", "currency")
    op.drop_column("consultancy_services", "default_fee")
