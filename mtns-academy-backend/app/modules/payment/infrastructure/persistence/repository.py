from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.payment.domain.entities import Payment, PaymentEvent, PaymentStatus, Refund, RefundStatus
from app.modules.payment.domain.interfaces import IPaymentEventRepository, IPaymentRepository, IRefundRepository
from app.modules.payment.infrastructure.persistence.mapper import (
    map_event_to_domain,
    map_event_to_persistence,
    map_payment_to_domain,
    map_payment_to_persistence,
    map_refund_to_domain,
    map_refund_to_persistence,
)
from app.modules.payment.infrastructure.persistence.models import PaymentEventModel, PaymentModel, RefundModel

# States a payment can still move out of; the reconciliation sweep looks here.
UNSETTLED = (PaymentStatus.INITIATED.value, PaymentStatus.PENDING.value)


class SQLAlchemyPaymentRepository(IPaymentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, payment: Payment) -> Payment:
        orm = map_payment_to_persistence(payment)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_payment_to_domain(orm)

    async def update(self, payment: Payment) -> Payment:
        orm = map_payment_to_persistence(payment)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_payment_to_domain(merged)

    async def get_by_uuid(self, uuid: str) -> Payment | None:
        stmt = select(PaymentModel).where(PaymentModel.uuid == uuid)
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_by_merchant_ref(self, merchant_ref: str) -> Payment | None:
        stmt = select(PaymentModel).where(PaymentModel.merchant_ref == merchant_ref)
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(PaymentModel.counseling_booking_id == booking_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_refundable_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(
                PaymentModel.counseling_booking_id == booking_id,
                PaymentModel.status.in_(
                    (PaymentStatus.SUCCEEDED.value, PaymentStatus.PARTIALLY_REFUNDED.value)
                ),
            )
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_by_it_service_payment_id(
        self, it_service_payment_id: int
    ) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(PaymentModel.it_service_payment_id == it_service_payment_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_refundable_by_it_service_payment_id(
        self, it_service_payment_id: int
    ) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(
                PaymentModel.it_service_payment_id == it_service_payment_id,
                PaymentModel.status.in_(
                    (PaymentStatus.SUCCEEDED.value, PaymentStatus.PARTIALLY_REFUNDED.value)
                ),
            )
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_by_rd_service_payment_id(self, rd_service_payment_id: int) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(PaymentModel.rd_service_payment_id == rd_service_payment_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_refundable_by_rd_service_payment_id(
        self, rd_service_payment_id: int
    ) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(
                PaymentModel.rd_service_payment_id == rd_service_payment_id,
                PaymentModel.status.in_(
                    (PaymentStatus.SUCCEEDED.value, PaymentStatus.PARTIALLY_REFUNDED.value)
                ),
            )
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_by_guest_course_order_id(
        self, guest_course_order_id: int
    ) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(PaymentModel.guest_course_order_id == guest_course_order_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        stmt = select(PaymentModel).where(PaymentModel.idempotency_key == key)
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def get_for_update(self, payment_id: int) -> Payment | None:
        """Load with FOR UPDATE.

        A webhook and the reconciliation sweep can reach the same payment at the
        same moment. Without the lock both read `pending`, both call verify, and
        both try to activate the enrollment.
        """
        stmt = select(PaymentModel).where(PaymentModel.id == payment_id).with_for_update()
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

    async def list_all(
        self,
        user_id: int | None = None,
        enrollment_id: int | None = None,
        status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Payment], int]:
        base = select(PaymentModel)
        if user_id is not None:
            base = base.where(PaymentModel.user_id == user_id)
        if enrollment_id is not None:
            base = base.where(PaymentModel.enrollment_id == enrollment_id)
        if status is not None:
            base = base.where(PaymentModel.status == status.value)

        total = (await self.session.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        stmt = base.order_by(PaymentModel.created_at.desc()).offset(pagination.offset).limit(pagination.limit)
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_payment_to_domain(r) for r in rows], total

    async def list_stuck(self, older_than: datetime, limit: int = 100) -> list[Payment]:
        stmt = (
            select(PaymentModel)
            .where(PaymentModel.status.in_(UNSETTLED), PaymentModel.created_at < older_than)
            .order_by(PaymentModel.created_at.asc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_payment_to_domain(r) for r in rows]


class SQLAlchemyPaymentEventRepository(IPaymentEventRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record(self, event: PaymentEvent) -> PaymentEvent | None:
        """Insert the event, or return None when the gateway has sent it before.

        The unique constraint on (provider, provider_event_id) is the dedupe
        mechanism: gateways retry aggressively, and catching the IntegrityError
        is how a repeat is recognised without a read-then-write race.
        """
        orm = map_event_to_persistence(event)
        savepoint = await self.session.begin_nested()
        try:
            self.session.add(orm)
            await self.session.flush()
        except IntegrityError:
            await savepoint.rollback()
            return None
        await self.session.refresh(orm)
        return map_event_to_domain(orm)

    async def list_for_payment(self, payment_id: int) -> list[PaymentEvent]:
        stmt = (
            select(PaymentEventModel)
            .where(PaymentEventModel.payment_id == payment_id)
            .order_by(PaymentEventModel.received_at.asc())
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_event_to_domain(r) for r in rows]


class SQLAlchemyRefundRepository(IRefundRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, refund: Refund) -> Refund:
        orm = map_refund_to_persistence(refund)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)
        return map_refund_to_domain(orm)

    async def update(self, refund: Refund) -> Refund:
        orm = map_refund_to_persistence(refund)
        merged = await self.session.merge(orm)
        await self.session.flush()
        await self.session.refresh(merged)
        return map_refund_to_domain(merged)

    async def succeeded_total_for_payment(self, payment_id: int) -> Decimal:
        stmt = select(func.coalesce(func.sum(RefundModel.amount), 0)).where(
            RefundModel.payment_id == payment_id, RefundModel.status == RefundStatus.SUCCEEDED.value
        )
        return Decimal((await self.session.execute(stmt)).scalar_one())

    async def list_for_payment(self, payment_id: int) -> list[Refund]:
        stmt = select(RefundModel).where(RefundModel.payment_id == payment_id).order_by(RefundModel.created_at.asc())
        rows = (await self.session.execute(stmt)).scalars().all()
        return [map_refund_to_domain(r) for r in rows]
