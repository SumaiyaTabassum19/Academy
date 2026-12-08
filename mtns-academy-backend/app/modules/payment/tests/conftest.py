from datetime import UTC, datetime
from decimal import Decimal

import pytest
import uuid_utils

from app.core.event_bus import InMemoryEventBus
from app.core.pagination import PaginationParams
from app.modules.course_enrollment.domain.entities import CourseEnrollment
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.payment.domain.entities import Payment, PaymentEvent, PaymentStatus, Refund, RefundStatus
from app.modules.payment.domain.interfaces import IPaymentEventRepository, IPaymentRepository, IRefundRepository
from app.modules.payment.infrastructure.gateways.fake import FakePaymentGateway


class InMemoryPaymentRepository(IPaymentRepository):
    def __init__(self) -> None:
        self.store: dict[int, Payment] = {}
        self._next_id = 1

    async def create(self, payment: Payment) -> Payment:
        if any(p.idempotency_key == payment.idempotency_key for p in self.store.values()):
            raise ValueError("duplicate idempotency_key")
        payment.id = self._next_id
        self._next_id += 1
        payment.uuid = str(uuid_utils.uuid7())
        payment.created_at = datetime.now(UTC)
        self.store[payment.id] = payment
        return payment

    async def update(self, payment: Payment) -> Payment:
        assert payment.id is not None
        self.store[payment.id] = payment
        return payment

    async def get_by_uuid(self, uuid: str) -> Payment | None:
        return next((p for p in self.store.values() if p.uuid == uuid), None)

    async def get_by_merchant_ref(self, merchant_ref: str) -> Payment | None:
        return next((p for p in self.store.values() if p.merchant_ref == merchant_ref), None)

    async def get_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        matches = [
            payment
            for payment in self.store.values()
            if payment.counseling_booking_id == booking_id
        ]
        return max(matches, key=lambda payment: payment.id or 0, default=None)

    async def get_by_it_service_payment_id(self, it_service_payment_id: int) -> Payment | None:
        matches = [
            payment
            for payment in self.store.values()
            if payment.it_service_payment_id == it_service_payment_id
        ]
        return max(matches, key=lambda payment: payment.id or 0, default=None)

    async def get_by_rd_service_payment_id(self, rd_service_payment_id: int) -> Payment | None:
        matches = [
            payment
            for payment in self.store.values()
            if payment.rd_service_payment_id == rd_service_payment_id
        ]
        return max(matches, key=lambda payment: payment.id or 0, default=None)
    async def get_by_guest_course_order_id(
        self, guest_course_order_id: int
    ) -> Payment | None:
        matches = [
            payment
            for payment in self.store.values()
            if payment.guest_course_order_id == guest_course_order_id
        ]
        return max(matches, key=lambda payment: payment.id or 0, default=None)

    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        return next((p for p in self.store.values() if p.idempotency_key == key), None)

    async def get_for_update(self, payment_id: int) -> Payment | None:
        return self.store.get(payment_id)

    async def list_all(
        self,
        user_id: int | None = None,
        enrollment_id: int | None = None,
        status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Payment], int]:
        items = list(self.store.values())
        if user_id is not None:
            items = [p for p in items if p.user_id == user_id]
        if enrollment_id is not None:
            items = [p for p in items if p.enrollment_id == enrollment_id]
        if status is not None:
            items = [p for p in items if p.status == status]
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)

    async def list_stuck(self, older_than: datetime, limit: int = 100) -> list[Payment]:
        return [
            p
            for p in self.store.values()
            if p.status in (PaymentStatus.INITIATED, PaymentStatus.PENDING)
            and (p.created_at or datetime.now(UTC)) < older_than
        ][:limit]


class InMemoryPaymentEventRepository(IPaymentEventRepository):
    def __init__(self) -> None:
        self.store: list[PaymentEvent] = []
        self._next_id = 1

    async def record(self, event: PaymentEvent) -> PaymentEvent | None:
        # Mirrors the unique (provider, provider_event_id) constraint.
        if event.provider_event_id is not None and any(
            e.provider == event.provider and e.provider_event_id == event.provider_event_id for e in self.store
        ):
            return None
        event.id = self._next_id
        self._next_id += 1
        event.uuid = str(uuid_utils.uuid7())
        event.received_at = datetime.now(UTC)
        self.store.append(event)
        return event

    async def list_for_payment(self, payment_id: int) -> list[PaymentEvent]:
        return [e for e in self.store if e.payment_id == payment_id]


class InMemoryRefundRepository(IRefundRepository):
    def __init__(self) -> None:
        self.store: dict[int, Refund] = {}
        self._next_id = 1

    async def create(self, refund: Refund) -> Refund:
        refund.id = self._next_id
        self._next_id += 1
        refund.uuid = str(uuid_utils.uuid7())
        self.store[refund.id] = refund
        return refund

    async def update(self, refund: Refund) -> Refund:
        assert refund.id is not None
        self.store[refund.id] = refund
        return refund

    async def succeeded_total_for_payment(self, payment_id: int) -> Decimal:
        return sum(
            (
                r.amount
                for r in self.store.values()
                if r.payment_id == payment_id and r.status == RefundStatus.SUCCEEDED
            ),
            Decimal("0"),
        )

    async def list_for_payment(self, payment_id: int) -> list[Refund]:
        return [r for r in self.store.values() if r.payment_id == payment_id]


class StubEnrollmentRepository(ICourseEnrollmentRepository):
    """Only what the payment use cases touch."""

    def __init__(self) -> None:
        self.store: dict[int, CourseEnrollment] = {}

    async def create(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        enrollment.id = enrollment.id or (max(self.store) + 1 if self.store else 1)
        self.store[enrollment.id] = enrollment
        return enrollment

    async def update(self, enrollment: CourseEnrollment) -> CourseEnrollment:
        assert enrollment.id is not None
        self.store[enrollment.id] = enrollment
        return enrollment

    async def get_by_id(self, enrollment_id: int) -> CourseEnrollment | None:
        return self.store.get(enrollment_id)

    async def get_by_uuid(self, uuid: str) -> CourseEnrollment | None:
        return next((e for e in self.store.values() if e.uuid == uuid), None)

    async def get_by_course_and_student(self, course_id: int, student_id: int) -> CourseEnrollment | None:
        return next((e for e in self.store.values() if e.course_id == course_id and e.student_id == student_id), None)

    async def list_all(
        self,
        course_id: int | None = None,
        student_id: int | None = None,
        enrollment_status: object = None,
        payment_status: object = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseEnrollment], int]:
        items = list(self.store.values())
        return items, len(items)


@pytest.fixture
def payment_repo() -> InMemoryPaymentRepository:
    return InMemoryPaymentRepository()


@pytest.fixture
def event_repo() -> InMemoryPaymentEventRepository:
    return InMemoryPaymentEventRepository()


@pytest.fixture
def refund_repo() -> InMemoryRefundRepository:
    return InMemoryRefundRepository()


@pytest.fixture
def enrollment_repo() -> StubEnrollmentRepository:
    return StubEnrollmentRepository()


@pytest.fixture
def gateway() -> FakePaymentGateway:
    return FakePaymentGateway()


@pytest.fixture
def event_bus() -> InMemoryEventBus:
    return InMemoryEventBus()

