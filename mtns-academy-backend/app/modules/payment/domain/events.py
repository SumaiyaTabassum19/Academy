from dataclasses import dataclass


@dataclass(frozen=True)
class PaymentInitiatedEvent:
    payment_uuid: str
    enrollment_id: int | None
    user_id: int
    provider: str
    counseling_booking_id: int | None = None
    consultancy_request_id: int | None = None


@dataclass(frozen=True)
class PaymentSucceededEvent:
    """Published only after the enrollment has been activated in the same
    transaction. Everything subscribing to this may be eventually consistent."""

    payment_uuid: str
    enrollment_id: int | None
    user_id: int
    amount: str
    currency: str
    counseling_booking_id: int | None = None
    consultancy_request_id: int | None = None


@dataclass(frozen=True)
class PaymentFailedEvent:
    payment_uuid: str
    enrollment_id: int | None
    user_id: int
    failure_code: str | None
    counseling_booking_id: int | None = None
    consultancy_request_id: int | None = None


@dataclass(frozen=True)
class RefundProcessedEvent:
    refund_uuid: str
    payment_uuid: str
    user_id: int
    amount: str
    fully_refunded: bool
    counseling_booking_id: int | None = None
    consultancy_request_id: int | None = None
