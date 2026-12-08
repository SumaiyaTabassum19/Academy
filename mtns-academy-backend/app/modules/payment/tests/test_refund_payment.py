from decimal import Decimal

import pytest

from app.core.money import Currency
from app.modules.course_enrollment.domain.entities import CourseEnrollment, EnrollmentStatus
from app.modules.course_enrollment.domain.entities import PaymentStatus as EnrollmentPaymentStatus
from app.modules.payment.domain.entities import Payment, PaymentProvider, PaymentStatus, RefundStatus
from app.modules.payment.domain.exceptions import PaymentNotRefundableError, RefundExceedsPaymentError
from app.modules.payment.use_cases.refund_payment import RefundPaymentCommand, RefundPaymentUseCase

AMOUNT = Decimal("1000.00")


async def _paid(payment_repo, enrollment_repo, gateway) -> Payment:
    enrollment = await enrollment_repo.create(
        CourseEnrollment(course_id=1, student_id=1, uuid="enr-1", total_amount=AMOUNT)
    )
    enrollment.activate()
    enrollment.payment_status = EnrollmentPaymentStatus.PAID
    await enrollment_repo.update(enrollment)

    payment = await payment_repo.create(
        Payment(
            enrollment_id=enrollment.id,
            user_id=1,
            provider=PaymentProvider.FAKE,
            amount=AMOUNT,
            currency=Currency.BDT,
            idempotency_key="key-1",
            merchant_ref="MTNS-REFUND-1",
            gateway_transaction_id="FAKE-TXN-1",
            status=PaymentStatus.SUCCEEDED,
        )
    )
    gateway.expect(payment.merchant_ref, AMOUNT)
    return payment


def _use_case(payment_repo, refund_repo, enrollment_repo, gateway, event_bus) -> RefundPaymentUseCase:
    return RefundPaymentUseCase(
        payment_repo=payment_repo,
        refund_repo=refund_repo,
        enrollment_repo=enrollment_repo,
        gateway=gateway,
        event_bus=event_bus,
    )


@pytest.mark.asyncio
async def test_a_full_refund_revokes_access(payment_repo, refund_repo, enrollment_repo, gateway, event_bus) -> None:
    payment = await _paid(payment_repo, enrollment_repo, gateway)

    result = await _use_case(payment_repo, refund_repo, enrollment_repo, gateway, event_bus).execute(
        RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=AMOUNT, requested_by=9, reason="changed mind")
    )

    assert result.refund.status == RefundStatus.SUCCEEDED
    assert result.payment.status == PaymentStatus.REFUNDED

    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.payment_status == EnrollmentPaymentStatus.REFUNDED
    assert enrollment.enrollment_status == EnrollmentStatus.CANCELLED


@pytest.mark.asyncio
async def test_a_partial_refund_leaves_access_intact(
    payment_repo, refund_repo, enrollment_repo, gateway, event_bus
) -> None:
    payment = await _paid(payment_repo, enrollment_repo, gateway)

    result = await _use_case(payment_repo, refund_repo, enrollment_repo, gateway, event_bus).execute(
        RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=Decimal("400.00"), requested_by=9)
    )

    assert result.payment.status == PaymentStatus.PARTIALLY_REFUNDED
    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.enrollment_status == EnrollmentStatus.ACTIVE


@pytest.mark.asyncio
async def test_refunds_cannot_exceed_the_payment(
    payment_repo, refund_repo, enrollment_repo, gateway, event_bus
) -> None:
    """Checked before the gateway is called — over-refunding is not something
    to discover after the money has left."""
    payment = await _paid(payment_repo, enrollment_repo, gateway)
    use_case = _use_case(payment_repo, refund_repo, enrollment_repo, gateway, event_bus)

    await use_case.execute(
        RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=Decimal("600.00"), requested_by=9)
    )

    with pytest.raises(RefundExceedsPaymentError):
        await use_case.execute(
            RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=Decimal("500.00"), requested_by=9)
        )

    assert gateway.refunds["FAKE-TXN-1"] == Decimal("600.00")


@pytest.mark.asyncio
async def test_two_partial_refunds_totalling_the_payment_close_it(
    payment_repo, refund_repo, enrollment_repo, gateway, event_bus
) -> None:
    payment = await _paid(payment_repo, enrollment_repo, gateway)
    use_case = _use_case(payment_repo, refund_repo, enrollment_repo, gateway, event_bus)

    await use_case.execute(
        RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=Decimal("600.00"), requested_by=9)
    )
    final = await use_case.execute(
        RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=Decimal("400.00"), requested_by=9)
    )

    assert final.payment.status == PaymentStatus.REFUNDED
    enrollment = await enrollment_repo.get_by_id(payment.enrollment_id)
    assert enrollment.enrollment_status == EnrollmentStatus.CANCELLED


@pytest.mark.asyncio
async def test_an_unpaid_payment_cannot_be_refunded(
    payment_repo, refund_repo, enrollment_repo, gateway, event_bus
) -> None:
    enrollment = await enrollment_repo.create(CourseEnrollment(course_id=1, student_id=1, uuid="enr-2"))
    payment = await payment_repo.create(
        Payment(
            enrollment_id=enrollment.id,
            user_id=1,
            provider=PaymentProvider.FAKE,
            amount=AMOUNT,
            idempotency_key="key-2",
            merchant_ref="MTNS-REFUND-2",
        )
    )

    with pytest.raises(PaymentNotRefundableError):
        await _use_case(payment_repo, refund_repo, enrollment_repo, gateway, event_bus).execute(
            RefundPaymentCommand(payment_uuid=str(payment.uuid), amount=AMOUNT, requested_by=9)
        )
