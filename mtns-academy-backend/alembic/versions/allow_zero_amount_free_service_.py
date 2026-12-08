"""allow zero amount free service quotations

Revision ID: b91398430e67
Revises: f4a9c7d21e60
"""
from typing import Sequence, Union

from alembic import op

revision: str = "b91398430e67"
down_revision: Union[str, Sequence[str], None] = "f4a9c7d21e60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # IT quotations
    op.drop_constraint(
        "ck_it_service_quotation_total_positive",
        "it_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_it_service_quotation_total_positive",
        "it_service_quotations",
        "total_amount >= 0",
    )
    op.drop_constraint(
        "ck_it_service_quotation_advance_valid",
        "it_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_it_service_quotation_advance_valid",
        "it_service_quotations",
        "advance_amount >= 0 AND advance_amount <= total_amount",
    )

    # R&D quotations
    op.drop_constraint(
        "ck_rd_quotation_total_positive",
        "rd_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_rd_quotation_total_positive",
        "rd_service_quotations",
        "total_amount >= 0",
    )
    op.drop_constraint(
        "ck_rd_quotation_advance_valid",
        "rd_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_rd_quotation_advance_valid",
        "rd_service_quotations",
        "advance_amount >= 0 AND advance_amount <= total_amount",
    )


def downgrade() -> None:
    # Downgrade requires that no zero-value quotations exist.
    op.drop_constraint(
        "ck_rd_quotation_advance_valid",
        "rd_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_rd_quotation_advance_valid",
        "rd_service_quotations",
        "advance_amount > 0 AND advance_amount <= total_amount",
    )
    op.drop_constraint(
        "ck_rd_quotation_total_positive",
        "rd_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_rd_quotation_total_positive",
        "rd_service_quotations",
        "total_amount > 0",
    )

    op.drop_constraint(
        "ck_it_service_quotation_advance_valid",
        "it_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_it_service_quotation_advance_valid",
        "it_service_quotations",
        "advance_amount > 0 AND advance_amount <= total_amount",
    )
    op.drop_constraint(
        "ck_it_service_quotation_total_positive",
        "it_service_quotations",
        type_="check",
    )
    op.create_check_constraint(
        "ck_it_service_quotation_total_positive",
        "it_service_quotations",
        "total_amount > 0",
    )
