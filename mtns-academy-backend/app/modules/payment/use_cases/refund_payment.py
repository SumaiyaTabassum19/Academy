"""Returning money and updating the access purchased by a payment."""

from dataclasses import dataclass
from decimal import Decimal

from app.core.event_bus import IEventBus
from app.modules.course_enrollment.domain.entities import PaymentStatus as EnrollmentPaymentStatus
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository
from app.modules.payment.domain.entities import Payment, Refund, RefundStatus
from app.modules.payment.domain.events import RefundProcessedEvent
from app.modules.payment.domain.exceptions import (
    PaymentNotFoundError,
    PaymentNotRefundableError,
    RefundExceedsPaymentError,
)
from app.modules.payment.domain.gateway import IPaymentGateway
from app.modules.payment.domain.interfaces import IPaymentRepository, IRefundRepository


@dataclass(frozen=True)
class RefundPaymentCommand:
    payment_uuid: str
    amount: Decimal
    requested_by: int
    reason: str = ""


@dataclass(frozen=True)
class RefundPaymentResult:
    refund: Refund
    payment: Payment


class RefundPaymentUseCase:
    def __init__(
        self,
        payment_repo: IPaymentRepository,
        refund_repo: IRefundRepository,
        enrollment_repo: ICourseEnrollmentRepository,
        gateway: IPaymentGateway,
        event_bus: IEventBus,
        counseling_booking_repo: ICounselingBookingRepository | None = None,
        it_service_repo=None,
        rd_service_repo=None,
    ) -> None:
        self.payment_repo = payment_repo
        self.refund_repo = refund_repo
        self.enrollment_repo = enrollment_repo
        self.gateway = gateway
        self.event_bus = event_bus
        self.counseling_booking_repo = counseling_booking_repo
        self.it_service_repo = it_service_repo
        self.rd_service_repo = rd_service_repo

    async def execute(self, command: RefundPaymentCommand) -> RefundPaymentResult:
        payment = await self.payment_repo.get_by_uuid(command.payment_uuid)
        if payment is None:
            raise PaymentNotFoundError(f"Payment '{command.payment_uuid}' not found.")

        assert payment.id is not None
        if payment.gateway_transaction_id is None:
            raise PaymentNotRefundableError(
                "This payment has no gateway transaction to refund against."
            )

        if command.amount <= 0:
            raise RefundExceedsPaymentError("Refund amount must be greater than zero.")

        if payment.status.value not in ("succeeded", "partially_refunded"):
            raise PaymentNotRefundableError(
                "Only a successful or partially refunded payment can be refunded."
            )

        # A REQUESTED / PROCESSING / FAILED refund is an unresolved obligation.
        # Do not create another gateway refund until it has been reconciled.
        existing_refunds = await self.refund_repo.list_for_payment(payment.id)
        unresolved = [
            item for item in existing_refunds
            if item.status in (
                RefundStatus.REQUESTED,
                RefundStatus.PROCESSING,
                RefundStatus.FAILED,
            )
        ]
        if unresolved:
            raise PaymentNotRefundableError(
                "An earlier refund is unresolved. Reconcile or verify it with the payment provider before retrying."
            )

        already = await self.refund_repo.succeeded_total_for_payment(payment.id)
        if already + command.amount > payment.amount:
            raise RefundExceedsPaymentError(
                f"Refunding {command.amount} on top of {already} exceeds the payment of {payment.amount}."
            )

        refund = await self.refund_repo.create(
            Refund(
                payment_id=payment.id,
                amount=command.amount,
                reason=command.reason or None,
                requested_by=command.requested_by,
            )
        )

        # A transport exception has an unknown outcome: the provider may have
        # accepted the refund even though our request timed out. Keep PROCESSING
        # and never silently create a second refund.
        try:
            outcome = await self.gateway.refund(
                payment.gateway_transaction_id,
                command.amount,
                command.reason,
            )
        except Exception as exc:
            refund.status = RefundStatus.PROCESSING
            refund.raw_response = {
                "outcome": "unknown",
                "error": str(exc)[:1000],
            }
            saved_refund = await self.refund_repo.update(refund)
            await self._set_counseling_refund_status(payment, "refund_pending")
            return RefundPaymentResult(refund=saved_refund, payment=payment)

        if not outcome.succeeded:
            refund.mark_failed()
            refund.raw_response = outcome.raw
            saved_refund = await self.refund_repo.update(refund)
            await self._set_counseling_refund_status(payment, "refund_failed")
            return RefundPaymentResult(refund=saved_refund, payment=payment)

        refund.mark_succeeded(outcome.gateway_refund_id)
        refund.raw_response = outcome.raw
        saved_refund = await self.refund_repo.update(refund)

        refunded_total = already + command.amount
        payment.apply_refund(refunded_total)
        saved_payment = await self.payment_repo.update(payment)

        fully = refunded_total == payment.amount
        if fully:
            await self._sync_service_stage_refund(saved_payment)
            if saved_payment.counseling_booking_id is not None:
                await self._set_counseling_refund_status(saved_payment, "refunded")
            else:
                await self._revoke_course_access(saved_payment)
        elif saved_payment.counseling_booking_id is not None:
            await self._set_counseling_refund_status(saved_payment, "refund_pending")

        await self.event_bus.publish(
            RefundProcessedEvent(
                refund_uuid=saved_refund.uuid or "",
                payment_uuid=saved_payment.uuid or "",
                user_id=saved_payment.user_id,
                amount=str(command.amount),
                fully_refunded=fully,
                counseling_booking_id=saved_payment.counseling_booking_id,
            )
        )
        return RefundPaymentResult(refund=saved_refund, payment=saved_payment)

    async def _sync_service_stage_refund(self, payment: Payment) -> None:
        """Mark an IT/R&D stage refunded only after a full gateway refund."""
        if payment.it_service_payment_id is not None and self.it_service_repo is not None:
            stage_payment = await self.it_service_repo.get_payment_by_id(
                payment.it_service_payment_id,
                for_update=True,
            )
            if stage_payment is not None and stage_payment.payment_status == "succeeded":
                stage_payment.payment_status = "refunded"
                await self.it_service_repo.update_payment(stage_payment)

        if payment.rd_service_payment_id is not None and self.rd_service_repo is not None:
            stage_payment = await self.rd_service_repo.get_payment_by_id(
                payment.rd_service_payment_id,
                for_update=True,
            )
            if stage_payment is not None and stage_payment.payment_status == "succeeded":
                stage_payment.payment_status = "refunded"
                await self.rd_service_repo.update_payment(stage_payment)

    async def _set_counseling_refund_status(
        self,
        payment: Payment,
        status: str,
    ) -> None:
        if (
            payment.counseling_booking_id is None
            or self.counseling_booking_repo is None
        ):
            return

        booking = await self.counseling_booking_repo.get_by_id(
            payment.counseling_booking_id
        )
        if booking is None:
            return

        booking.payment_status = status
        await self.counseling_booking_repo.update(booking)

    async def _revoke_course_access(self, payment: Payment) -> None:
        """A fully refunded course payment revokes its course enrollment."""
        if payment.enrollment_id is None:
            return

        enrollment = await self.enrollment_repo.get_by_id(payment.enrollment_id)
        if enrollment is None:
            return

        enrollment.payment_status = EnrollmentPaymentStatus.REFUNDED
        enrollment.cancel()
        await self.enrollment_repo.update(enrollment)

