"""The rules that keep a payment from granting access it did not buy."""

from decimal import Decimal

import pytest

from app.core.money import Currency
from app.modules.course_enrollment.domain.entities import CourseEnrollment, EnrollmentStatus
from app.modules.course_enrollment.domain.entities import PaymentStatus as EnrollmentPaymentStatus
from app.modules.payment.domain.entities import Payment, PaymentProvider, PaymentStatus
from app.modules.payment.domain.events import PaymentSucceededEvent
from app.modules.payment.domain.exceptions import PaymentAmountMismatchError
from app.modules.payment.domain.gateway import GatewayCallback, GatewayVerification
from app.modules.payment.use_cases.confirm_payment import ConfirmPaymentUseCase

AMOUNT = Decimal("4850.00")


async def _seed(payment_repo, enrollment_repo, gateway=None, amount: Decimal = AMOUNT) -> Payment:
    enrollment = await enrollment_repo.create(
        CourseEnrollment(course_id=1, student_id=1, uuid="enr-1", total_amount=amount)
    )
    payment = await payment_repo.create(
        Payment(
            enrollment_id=enrollment.id,
            user_id=1,
            provider=PaymentProvider.FAKE,
            amount=amount,
            currency=Currency.BDT,
            idempotency_key="key-1",
            merchant_ref="MTNS-TEST-1",
        )
    )
    if gateway is not None:
        gateway.expect(payment.merchant_ref, amount)
    return payment


def _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus) -> ConfirmPaymentUseCase:
    return ConfirmPaymentUseCase(
        payment_repo=payment_repo,
        event_repo=event_repo,
        enrollment_repo=enrollment_repo,
        gateway=gateway,
        event_bus=event_bus,
    )


def _callback(event_id: str = "evt-1") -> GatewayCallback:
    return GatewayCallback(
        merchant_ref="MTNS-TEST-1",
        provider_event_id=event_id,
        event_type="payment.succeeded",
        signature_valid=True,
        gateway_transaction_id="FAKE-TXN-1",
        raw={"merchant_ref": "MTNS-TEST-1"},
    )


@pytest.mark.asyncio
async def test_a_verified_payment_succeeds_and_activates_the_enrolment(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    payment = await _seed(payment_repo, enrollment_repo, gateway)
    gateway.settle(payment.merchant_ref, succeeded=True)

    seen: list[PaymentSucceededEvent] = []

    async def handler(event: PaymentSucceededEvent) -> None:
        seen.append(event)

    event_bus.subscribe(PaymentSucceededEvent, handler)

    result = await _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus).from_callback(_callback())

    assert result.payment.status == PaymentStatus.SUCCEEDED
    assert result.payment.paid_at is not None

    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.payment_status == EnrollmentPaymentStatus.PAID
    assert enrollment.enrollment_status == EnrollmentStatus.ACTIVE

    # The event fires only after activation, so a subscriber can rely on it.
    assert len(seen) == 1


@pytest.mark.asyncio
async def test_a_declined_payment_fails_and_grants_nothing(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    payment = await _seed(payment_repo, enrollment_repo, gateway)
    gateway.settle(payment.merchant_ref, succeeded=False)

    result = await _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus).from_callback(_callback())

    assert result.payment.status == PaymentStatus.FAILED
    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.payment_status != EnrollmentPaymentStatus.PAID
    assert enrollment.enrollment_status != EnrollmentStatus.ACTIVE


@pytest.mark.asyncio
async def test_a_retried_webhook_is_recognised_and_not_processed_twice(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    """Gateways retry aggressively; the event row is the dedupe key."""
    payment = await _seed(payment_repo, enrollment_repo, gateway)
    gateway.settle(payment.merchant_ref, succeeded=True)
    use_case = _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus)

    first = await use_case.from_callback(_callback("evt-1"))
    second = await use_case.from_callback(_callback("evt-1"))

    assert first.already_processed is False
    assert second.already_processed is True
    assert len(await event_repo.list_for_payment(payment.id)) == 1


@pytest.mark.asyncio
async def test_a_failed_webhook_arriving_after_success_cannot_undo_it(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    """Out-of-order delivery is rejected by the state machine, not by ordering."""
    payment = await _seed(payment_repo, enrollment_repo, gateway)
    gateway.settle(payment.merchant_ref, succeeded=True)
    use_case = _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus)

    await use_case.from_callback(_callback("evt-1"))

    gateway.settle(payment.merchant_ref, succeeded=False)
    late = await use_case.from_callback(_callback("evt-2"))

    assert late.already_processed is True
    assert late.payment.status == PaymentStatus.SUCCEEDED


@pytest.mark.asyncio
async def test_an_amount_mismatch_is_refused_and_activates_nothing(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    """The single most important assertion in the payment module.

    A gateway reporting a different amount means a tampered callback or a real
    discrepancy. Either way the student must not get the course.
    """
    payment = await _seed(payment_repo, enrollment_repo, gateway, amount=Decimal("4850.00"))
    # The gateway believes a far smaller amount was paid.
    gateway.expect(payment.merchant_ref, Decimal("1.00"))
    gateway.settle(payment.merchant_ref, succeeded=True)

    with pytest.raises(PaymentAmountMismatchError):
        await _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus).from_callback(_callback())

    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.payment_status != EnrollmentPaymentStatus.PAID
    assert enrollment.enrollment_status != EnrollmentStatus.ACTIVE


@pytest.mark.asyncio
async def test_a_currency_mismatch_is_refused(payment_repo, event_repo, enrollment_repo, gateway, event_bus) -> None:
    payment = await _seed(payment_repo, enrollment_repo, gateway)
    gateway.expect(payment.merchant_ref, AMOUNT, Currency.USD)
    gateway.settle(payment.merchant_ref, succeeded=True)

    with pytest.raises(PaymentAmountMismatchError):
        await _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus).from_callback(_callback())


@pytest.mark.asyncio
async def test_an_unsigned_callback_still_settles_via_verification(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus
) -> None:
    """Signature state is audit data, not the decision.

    bKash sends no signature at all. The outcome comes from verify() either way,
    so an unsigned callback is recorded as unsigned and still settled correctly.
    """
    payment = await _seed(payment_repo, enrollment_repo, gateway)
    gateway.settle(payment.merchant_ref, succeeded=True)

    unsigned = GatewayCallback(
        merchant_ref=payment.merchant_ref,
        provider_event_id="evt-unsigned",
        event_type="payment.succeeded",
        signature_valid=False,
        gateway_transaction_id="FAKE-TXN-1",
        raw={},
    )
    result = await _use_case(payment_repo, event_repo, enrollment_repo, gateway, event_bus).from_callback(unsigned)

    assert result.payment.status == PaymentStatus.SUCCEEDED
    stored = await event_repo.list_for_payment(payment.id)
    assert stored[0].signature_valid is False



@pytest.mark.asyncio
@pytest.mark.parametrize("gateway_status", ["PENDING", "PROCESSING"])
async def test_a_pending_gateway_response_does_not_fail_or_activate_payment(
    payment_repo, event_repo, enrollment_repo, gateway, event_bus, monkeypatch, gateway_status
) -> None:
    """An asynchronous gateway result must wait for final verification."""
    payment = await _seed(payment_repo, enrollment_repo, gateway)

    async def verify(merchant_ref: str, gateway_transaction_id: str | None) -> GatewayVerification:
        return GatewayVerification(
            merchant_ref=merchant_ref,
            succeeded=False,
            amount=AMOUNT,
            currency=Currency.BDT,
            gateway_transaction_id="SSL-TXN-PENDING",
            gateway_status=gateway_status,
            raw={"status": gateway_status},
        )

    monkeypatch.setattr(gateway, "verify", verify)

    result = await _use_case(
        payment_repo, event_repo, enrollment_repo, gateway, event_bus
    ).from_callback(_callback())

    assert result.payment.status == PaymentStatus.PENDING
    assert result.payment.gateway_status == gateway_status
    assert result.payment.gateway_transaction_id == "SSL-TXN-PENDING"
    assert result.payment.raw_response == {"status": gateway_status}

    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.payment_status != EnrollmentPaymentStatus.PAID
    assert enrollment.enrollment_status != EnrollmentStatus.ACTIVE
