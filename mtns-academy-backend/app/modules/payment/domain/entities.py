from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from app.core.money import Currency
from app.modules.payment.domain.exceptions import (
    InvalidPaymentStatusTransitionError,
    PaymentNotRefundableError,
    RefundExceedsPaymentError,
)

JsonDict = dict[str, object]


class PaymentProvider(StrEnum):
    SSLCOMMERZ = "sslcommerz"
    BKASH = "bkash"
    NAGAD = "nagad"
    ROCKET = "rocket"
    MANUAL = "manual"
    FAKE = "fake"


class PaymentStatus(StrEnum):
    INITIATED = "initiated"
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


TERMINAL = {
    PaymentStatus.SUCCEEDED,
    PaymentStatus.FAILED,
    PaymentStatus.CANCELLED,
    PaymentStatus.EXPIRED,
    PaymentStatus.REFUNDED,
    PaymentStatus.PARTIALLY_REFUNDED,
}

# A payment only ever moves forward. Gateways retry and deliver out of order, so
# the state machine — not handler ordering — is what rejects a `failed` webhook
# arriving after a `succeeded` one.
ALLOWED: dict[PaymentStatus, set[PaymentStatus]] = {
    PaymentStatus.INITIATED: {
        PaymentStatus.PENDING,
        PaymentStatus.SUCCEEDED,
        PaymentStatus.FAILED,
        PaymentStatus.CANCELLED,
        PaymentStatus.EXPIRED,
    },
    PaymentStatus.PENDING: {
        PaymentStatus.SUCCEEDED,
        PaymentStatus.FAILED,
        PaymentStatus.CANCELLED,
        PaymentStatus.EXPIRED,
    },
    PaymentStatus.SUCCEEDED: {PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED},
    PaymentStatus.PARTIALLY_REFUNDED: {PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED},
    PaymentStatus.FAILED: set(),
    PaymentStatus.CANCELLED: set(),
    PaymentStatus.EXPIRED: set(),
    PaymentStatus.REFUNDED: set(),
}


class RefundStatus(StrEnum):
    REQUESTED = "requested"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class PaymentEventSource(StrEnum):
    WEBHOOK = "webhook"
    CALLBACK = "callback"
    POLL = "poll"
    ADMIN = "admin"


@dataclass
class Payment:
    enrollment_id: int | None
    user_id: int | None
    provider: PaymentProvider
    amount: Decimal
    idempotency_key: str
    merchant_ref: str
    counseling_booking_id: int | None = None
    it_service_payment_id: int | None = None
    rd_service_payment_id: int | None = None
    consultancy_request_id: int | None = None
    id: int | None = None
    uuid: str | None = None
    currency: Currency = Currency.BDT
    status: PaymentStatus = PaymentStatus.INITIATED
    gateway_transaction_id: str | None = None
    gateway_status: str | None = None
    redirect_url: str | None = None
    paid_at: datetime | None = None
    failure_code: str | None = None
    failure_reason: str | None = None
    raw_response: JsonDict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None
    guest_course_order_id: int | None = None

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL

    def _transition(self, target: PaymentStatus) -> None:
        if target not in ALLOWED[self.status]:
            raise InvalidPaymentStatusTransitionError(
                f"Cannot move a payment from '{self.status.value}' to '{target.value}'."
            )
        self.status = target

    def mark_pending(self, gateway_transaction_id: str | None = None) -> None:
        self._transition(PaymentStatus.PENDING)
        if gateway_transaction_id:
            self.gateway_transaction_id = gateway_transaction_id

    def mark_succeeded(self, gateway_transaction_id: str, raw: JsonDict | None = None) -> None:
        self._transition(PaymentStatus.SUCCEEDED)
        self.gateway_transaction_id = gateway_transaction_id
        self.paid_at = datetime.now(UTC)
        self.raw_response = raw

    def mark_failed(self, code: str | None = None, reason: str | None = None, raw: JsonDict | None = None) -> None:
        self._transition(PaymentStatus.FAILED)
        self.failure_code = code
        self.failure_reason = reason
        self.raw_response = raw

    def mark_cancelled(self) -> None:
        self._transition(PaymentStatus.CANCELLED)

    def mark_expired(self) -> None:
        self._transition(PaymentStatus.EXPIRED)

    def apply_refund(self, refunded_total: Decimal) -> None:
        """Move to refunded or partially refunded given the new refunded total."""
        if self.status not in (PaymentStatus.SUCCEEDED, PaymentStatus.PARTIALLY_REFUNDED):
            raise PaymentNotRefundableError("Only a succeeded payment can be refunded.")
        if refunded_total > self.amount:
            raise RefundExceedsPaymentError(f"Refunds totalling {refunded_total} exceed the payment of {self.amount}.")
        self._transition(PaymentStatus.REFUNDED if refunded_total == self.amount else PaymentStatus.PARTIALLY_REFUNDED)


@dataclass
class PaymentEvent:
    """An append-only record of everything a gateway told us.

    Doubles as the webhook dedupe key: ``(provider, provider_event_id)`` is
    unique, so a retried delivery fails to insert and is recognised as a repeat
    rather than processed twice.
    """

    payment_id: int
    source: PaymentEventSource
    provider: PaymentProvider
    event_type: str
    id: int | None = None
    uuid: str | None = None
    signature_valid: bool = False
    provider_event_id: str | None = None
    payload: JsonDict = field(default_factory=dict)
    received_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None


@dataclass
class Refund:
    payment_id: int
    amount: Decimal
    requested_by: int
    id: int | None = None
    uuid: str | None = None
    reason: str | None = None
    status: RefundStatus = RefundStatus.REQUESTED
    gateway_refund_id: str | None = None
    approved_by: int | None = None
    raw_response: JsonDict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    def mark_succeeded(self, gateway_refund_id: str | None = None) -> None:
        self.status = RefundStatus.SUCCEEDED
        self.gateway_refund_id = gateway_refund_id

    def mark_failed(self) -> None:
        self.status = RefundStatus.FAILED
