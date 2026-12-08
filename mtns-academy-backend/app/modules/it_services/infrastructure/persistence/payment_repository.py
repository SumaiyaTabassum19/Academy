from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
)
from app.modules.it_services.infrastructure.persistence.quotation_models import (
    ITServiceTrackingTokenModel,
    ITServiceQuotationModel,
    ITServicePaymentModel,
    ITServicePaymentProofModel,
)


class SQLAlchemyITServicePaymentRepository:
    """Persistence operations for IT Services quotations and payments."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_request_by_id(self, request_id: int):
        stmt = select(ITServiceRequestModel).where(
            ITServiceRequestModel.id == request_id,
            ITServiceRequestModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_tracking_token_by_hash(
        self, token_hash: str, *, for_update: bool = False
    ):
        stmt = select(ITServiceTrackingTokenModel).where(
            ITServiceTrackingTokenModel.token_hash == token_hash,
            ITServiceTrackingTokenModel.revoked_at.is_(None),
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_tracking_token(self, **values):
        record = ITServiceTrackingTokenModel(**values)
        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def update_tracking_token(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def get_quotation_by_id(
        self, quotation_id: int, *, for_update: bool = False
    ):
        stmt = select(ITServiceQuotationModel).where(
            ITServiceQuotationModel.id == quotation_id
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_quotation(self, request_id: int):
        stmt = (
            select(ITServiceQuotationModel)
            .where(ITServiceQuotationModel.request_id == request_id)
            .order_by(
                ITServiceQuotationModel.version.desc(),
                ITServiceQuotationModel.id.desc(),
            )
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_quotations(self, request_id: int):
        stmt = (
            select(ITServiceQuotationModel)
            .where(ITServiceQuotationModel.request_id == request_id)
            .order_by(ITServiceQuotationModel.version.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_quotation(self, **values):
        record = ITServiceQuotationModel(**values)
        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def update_quotation(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def get_payment_by_stage(
        self,
        quotation_id: int,
        payment_stage: str,
        *,
        for_update: bool = False,
    ):
        stmt = select(ITServicePaymentModel).where(
            ITServicePaymentModel.quotation_id == quotation_id,
            ITServicePaymentModel.payment_stage == payment_stage,
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_payment_by_id(
        self, payment_id: int, *, for_update: bool = False
    ):
        stmt = select(ITServicePaymentModel).where(
            ITServicePaymentModel.id == payment_id
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_payment(self, **values):
        record = ITServicePaymentModel(**values)
        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def update_payment(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def create_payment_proof(self, **values):
        record = ITServicePaymentProofModel(**values)
        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def get_payment_proofs(self, payment_id: int):
        stmt = (
            select(ITServicePaymentProofModel)
            .where(
                ITServicePaymentProofModel.it_service_payment_id == payment_id
            )
            .order_by(ITServicePaymentProofModel.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_payment_proof(self, record):
        await self.session.flush()
        await self.session.refresh(record)
        return record
