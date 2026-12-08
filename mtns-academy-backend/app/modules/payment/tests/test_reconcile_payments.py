from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.modules.course_enrollment.domain.entities import CourseEnrollment
from app.modules.payment.domain.entities import Payment, PaymentProvider, PaymentStatus
from app.modules.payment.use_cases.confirm_payment import ConfirmPaymentUseCase
from app.modules.payment.use_cases.reconcile_payments import ReconcilePaymentsUseCase

AMOUNT = Decimal("500.00")


async def _stuck(payment_repo, enrollment_repo, gateway, ref: str, age_minutes: int) -> Payment:
    enrollment = await enrollment_repo.create(CourseEnrollment(course_id=1, student_id=1, uuid=f"enr-{ref}"))
    payment = await payment_repo.create(
        Payment(
            enrollment_id=enrollment.id,
            user_id=1,
            provider=PaymentProvider.FAKE,
            amount=AMOUNT,
            idempotency_key=f"key-{ref}",
            merchant_ref=ref,
        )
    )
    payment.created_at = datetime.now(UTC) - timedelta(minutes=age_minutes)
    await payment_repo.update(payment)
    gateway.expect(ref, AMOUNT)
    return payment


@pytest.mark.asyncio
async def test_the_sweep_settles_payments_the_gateway_never_reported(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    """IPN delivery is unreliable here, so the sweep is the norm not the exception."""
    old = await _stuck(payment_repo, enrollment_repo, gateway, "OLD-1", age_minutes=120)
    await _stuck(payment_repo, enrollment_repo, gateway, "FRESH-1", age_minutes=1)
    gateway.settle("OLD-1", succeeded=True)
    gateway.settle("FRESH-1", succeeded=True)

    confirm = ConfirmPaymentUseCase(
        payment_repo=payment_repo,
        event_repo=event_repo,
        enrollment_repo=enrollment_repo,
        gateway=gateway,
        event_bus=event_bus,
    )
    result = await ReconcilePaymentsUseCase(payment_repo=payment_repo, confirm=confirm).execute()

    # Only the aged one is examined; a payment a minute old is still in flight.
    assert result.examined == 1
    assert result.settled == 1
    assert (await payment_repo.get_by_uuid(str(old.uuid))).status == PaymentStatus.SUCCEEDED


@pytest.mark.asyncio
async def test_one_unreachable_gateway_does_not_stop_the_sweep(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    await _stuck(payment_repo, enrollment_repo, gateway, "BROKEN-1", age_minutes=120)
    good = await _stuck(payment_repo, enrollment_repo, gateway, "GOOD-1", age_minutes=120)
    gateway.settle("GOOD-1", succeeded=True)

    original_verify = gateway.verify

    async def flaky(merchant_ref: str, txn: str | None):
        if merchant_ref == "BROKEN-1":
            raise ConnectionError("gateway unreachable")
        return await original_verify(merchant_ref, txn)

    gateway.verify = flaky

    confirm = ConfirmPaymentUseCase(
        payment_repo=payment_repo,
        event_repo=event_repo,
        enrollment_repo=enrollment_repo,
        gateway=gateway,
        event_bus=event_bus,
    )
    result = await ReconcilePaymentsUseCase(payment_repo=payment_repo, confirm=confirm).execute()

    assert result.examined == 2
    assert result.settled == 1
    assert result.still_unsettled == 1
    assert (await payment_repo.get_by_uuid(str(good.uuid))).status == PaymentStatus.SUCCEEDED
