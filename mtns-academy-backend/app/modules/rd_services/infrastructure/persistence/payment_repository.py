from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rd_services.infrastructure.persistence.models import (
    RDServiceRequestModel,
    RDServiceTrackingTokenModel,
    RDServiceQuotationModel,
    RDServicePaymentModel,
    RDServicePaymentProofModel,
)


class SQLAlchemyRDServicePaymentRepository:
    """Persistence operations for R&D quotations and payments."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def update_request(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def get_request_by_id(self, request_id: int):
        stmt = select(RDServiceRequestModel).where(
            RDServiceRequestModel.id == request_id,
            RDServiceRequestModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_tracking_token_by_hash(self, token_hash: str, *, for_update: bool = False):
        stmt = select(RDServiceTrackingTokenModel).where(
            RDServiceTrackingTokenModel.token_hash == token_hash,
            RDServiceTrackingTokenModel.revoked_at.is_(None),
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_tracking_token(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def get_quotation_by_id(self, quotation_id: int, *, for_update: bool = False):
        stmt = select(RDServiceQuotationModel).where(
            RDServiceQuotationModel.id == quotation_id
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_quotation(self, request_id: int):
        stmt = (
            select(RDServiceQuotationModel)
            .where(RDServiceQuotationModel.request_id == request_id)
            .order_by(RDServiceQuotationModel.version.desc(), RDServiceQuotationModel.id.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_payment_by_stage(
        self, quotation_id: int, payment_stage: str, *, for_update: bool = False
    ):
        stmt = select(RDServicePaymentModel).where(
            RDServicePaymentModel.quotation_id == quotation_id,
            RDServicePaymentModel.payment_stage == payment_stage,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_payment_by_id(self, payment_id: int, *, for_update: bool = False):
        stmt = select(RDServicePaymentModel).where(RDServicePaymentModel.id == payment_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_payment(self, **values):
        record = RDServicePaymentModel(**values)
        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def update_payment(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def get_payment_proofs(self, payment_id: int):
        stmt = (
            select(RDServicePaymentProofModel)
            .where(RDServicePaymentProofModel.rd_service_payment_id == payment_id)
            .order_by(RDServicePaymentProofModel.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
