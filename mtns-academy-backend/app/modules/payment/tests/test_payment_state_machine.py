"""The state machine, exercised directly.

Gateways deliver out of order and retry; these transitions are what makes that
safe, rather than any assumption about the order handlers run in.
"""

from decimal import Decimal

import pytest

from app.modules.payment.domain.entities import ALLOWED, Payment, PaymentProvider, PaymentStatus
from app.modules.payment.domain.exceptions import (
    InvalidPaymentStatusTransitionError,
    PaymentNotRefundableError,
    RefundExceedsPaymentError,
)


def _payment(status: PaymentStatus = PaymentStatus.INITIATED) -> Payment:
    return Payment(
        enrollment_id=1,
        user_id=1,
        provider=PaymentProvider.FAKE,
        amount=Decimal("100.00"),
        idempotency_key="k",
        merchant_ref="m",
        status=status,
    )


def test_a_succeeded_payment_cannot_be_failed() -> None:
    payment = _payment(PaymentStatus.SUCCEEDED)
    with pytest.raises(InvalidPaymentStatusTransitionError):
        payment.mark_failed()


def test_a_failed_payment_cannot_later_succeed() -> None:
    payment = _payment(PaymentStatus.FAILED)
    with pytest.raises(InvalidPaymentStatusTransitionError):
        payment.mark_succeeded("txn")


def test_a_cancelled_payment_is_final() -> None:
    for target in (PaymentStatus.SUCCEEDED, PaymentStatus.FAILED, PaymentStatus.PENDING):
        assert target not in ALLOWED[PaymentStatus.CANCELLED]


def test_every_status_has_an_explicit_transition_set() -> None:
    """A missing entry would raise KeyError at runtime instead of rejecting."""
    assert set(ALLOWED) == set(PaymentStatus)


def test_refunding_an_unpaid_payment_is_refused() -> None:
    with pytest.raises(PaymentNotRefundableError):
        _payment(PaymentStatus.PENDING).apply_refund(Decimal("10.00"))


def test_refunding_more_than_the_payment_is_refused() -> None:
    with pytest.raises(RefundExceedsPaymentError):
        _payment(PaymentStatus.SUCCEEDED).apply_refund(Decimal("100.01"))


def test_a_partial_refund_can_be_topped_up_to_a_full_one() -> None:
    payment = _payment(PaymentStatus.SUCCEEDED)
    payment.apply_refund(Decimal("40.00"))
    assert payment.status == PaymentStatus.PARTIALLY_REFUNDED

    payment.apply_refund(Decimal("100.00"))
    assert payment.status.value == PaymentStatus.REFUNDED.value


def test_a_fully_refunded_payment_is_final() -> None:
    payment = _payment(PaymentStatus.REFUNDED)
    with pytest.raises(PaymentNotRefundableError):
        payment.apply_refund(Decimal("100.00"))
