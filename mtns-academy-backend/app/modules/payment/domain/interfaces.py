from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal

from app.core.pagination import PaginationParams
from app.modules.payment.domain.entities import Payment, PaymentEvent, PaymentStatus, Refund


class IPaymentRepository(ABC):
    @abstractmethod
    async def create(self, payment: Payment) -> Payment:
        pass

    @abstractmethod
    async def update(self, payment: Payment) -> Payment:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> Payment | None:
        pass

    @abstractmethod
    async def get_by_merchant_ref(self, merchant_ref: str) -> Payment | None:
        pass

    @abstractmethod
    async def get_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        """Return the latest payment associated with a counselling booking."""
        pass

    async def get_refundable_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        """Return the latest successful or partially refunded counselling payment."""
        payment = await self.get_by_counseling_booking_id(booking_id)
        if payment and payment.status.value in ("succeeded", "partially_refunded"):
            return payment
        return None

    @abstractmethod
    async def get_by_it_service_payment_id(self, it_service_payment_id: int) -> Payment | None:
        """Return the latest payment associated with an IT Services payment stage."""
        pass

    async def get_refundable_by_it_service_payment_id(
        self, it_service_payment_id: int
    ) -> Payment | None:
        """Return the latest successful or partially refunded IT Services payment."""
        payment = await self.get_by_it_service_payment_id(it_service_payment_id)
        if payment and payment.status.value in ("succeeded", "partially_refunded"):
            return payment
        return None

    @abstractmethod
    async def get_by_rd_service_payment_id(self, rd_service_payment_id: int) -> Payment | None:
        """Return the latest payment associated with an R&D Services payment stage."""
        pass

    async def get_refundable_by_rd_service_payment_id(
        self, rd_service_payment_id: int
    ) -> Payment | None:
        """Return the latest successful or partially refunded R&D Services payment."""
        payment = await self.get_by_rd_service_payment_id(rd_service_payment_id)
        if payment and payment.status.value in ("succeeded", "partially_refunded"):
            return payment
        return None

    @abstractmethod
    async def get_by_guest_course_order_id(
        self, guest_course_order_id: int
    ) -> Payment | None:
        """Return the latest payment associated with a guest course order."""

    @abstractmethod
    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        """Used to answer a repeated request with the original payment."""

    @abstractmethod
    async def get_for_update(self, payment_id: int) -> Payment | None:
        """Load with a row lock.

        Webhooks and the reconciliation sweep can touch the same payment at the
        same moment; without the lock both could read `pending` and both act.
        """

    @abstractmethod
    async def list_all(
        self,
        user_id: int | None = None,
        enrollment_id: int | None = None,
        status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Payment], int]:
        pass

    @abstractmethod
    async def list_stuck(self, older_than: datetime, limit: int = 100) -> list[Payment]:
        """Payments still in a live state past ``older_than``.

        IPN delivery in this market is unreliable, so a sweep is how these are
        settled rather than an exception.
        """


class IPaymentEventRepository(ABC):
    @abstractmethod
    async def record(self, event: PaymentEvent) -> PaymentEvent | None:
        """Append an event, or return None when it is a duplicate delivery."""

    @abstractmethod
    async def list_for_payment(self, payment_id: int) -> list[PaymentEvent]:
        pass


class IRefundRepository(ABC):
    @abstractmethod
    async def create(self, refund: Refund) -> Refund:
        pass

    @abstractmethod
    async def update(self, refund: Refund) -> Refund:
        pass

    @abstractmethod
    async def succeeded_total_for_payment(self, payment_id: int) -> Decimal:
        """Sum of refunds already returned, used to cap further refunds."""

    @abstractmethod
    async def list_for_payment(self, payment_id: int) -> list[Refund]:
        pass
