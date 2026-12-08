"""Settling a payment against the gateway's own account of it.

Two rules govern this file.

**The callback is never believed.** Whatever a webhook or redirect claims, the
outcome comes from ``gateway.verify`` â€” a server-to-server call the caller
cannot forge â€” and the reported amount, currency and merchant reference must
match what was recorded. bKash's callback carries no signature at all, so
trusting payloads would make the weakest provider set the security floor.

**Activation shares this transaction.** ``InMemoryEventBus`` dispatches
synchronously, but its handlers open their own session and commit separately
(see ``app/modules/otp/infrastructure/event_handlers.py``). For money that is a
lost-update hazard: the handler would commit an activated enrollment, this
request could then roll back, and the student would hold free access with no
payment. So the enrollment is activated inline, and the event is published only
afterwards for the side effects that may be eventually consistent.
"""

import logging
from datetime import UTC, datetime
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select

from app.core.event_bus import IEventBus
from app.modules.course_enrollment.domain.entities import PaymentStatus as EnrollmentPaymentStatus
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.payment.domain.entities import Payment, PaymentEvent, PaymentEventSource, PaymentStatus
from app.modules.payment.domain.events import PaymentFailedEvent, PaymentSucceededEvent
from app.modules.payment.domain.exceptions import PaymentAmountMismatchError, PaymentNotFoundError
from app.modules.payment.domain.gateway import GatewayCallback, IPaymentGateway
from app.modules.payment.domain.interfaces import IPaymentEventRepository, IPaymentRepository
from app.modules.consultancy.infrastructure.persistence.models import ConsultancyRequestModel
from app.modules.guest_course_order.infrastructure.persistence.models import GuestCourseOrderModel

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ConfirmPaymentResult:
    payment: Payment
    already_processed: bool = False


class ConfirmPaymentUseCase:
    def __init__(
        self,
        payment_repo: IPaymentRepository,
        event_repo: IPaymentEventRepository,
        enrollment_repo: ICourseEnrollmentRepository,
        gateway: IPaymentGateway,
        event_bus: IEventBus,
        counseling_booking_repo=None,
        it_service_repo=None,
        rd_service_repo=None,
    ) -> None:
        self.payment_repo = payment_repo
        self.event_repo = event_repo
        self.enrollment_repo = enrollment_repo
        self.gateway = gateway
        self.event_bus = event_bus
        self.counseling_booking_repo = counseling_booking_repo
        self.it_service_repo = it_service_repo
        self.rd_service_repo = rd_service_repo

    async def from_callback(
        self, callback: GatewayCallback, source: PaymentEventSource = PaymentEventSource.WEBHOOK
    ) -> ConfirmPaymentResult:
        payment = await self.payment_repo.get_by_merchant_ref(callback.merchant_ref)
        if payment is None:
            raise PaymentNotFoundError(f"No payment for merchant reference '{callback.merchant_ref}'.")

        assert payment.id is not None
        recorded = await self.event_repo.record(
            PaymentEvent(
                payment_id=payment.id,
                source=source,
                provider=payment.provider,
                event_type=callback.event_type,
                signature_valid=callback.signature_valid,
                provider_event_id=callback.provider_event_id,
                payload=callback.raw,
            )
        )
        # The event row is written *first*. A duplicate delivery fails to insert
        # and stops here, so a retried webhook cannot settle a payment twice.
        if recorded is None:
            return ConfirmPaymentResult(payment=payment, already_processed=True)

        return await self.settle(payment.id, callback.gateway_transaction_id)

    async def settle(self, payment_id: int, gateway_transaction_id: str | None = None) -> ConfirmPaymentResult:
        """Ask the gateway what happened and move the payment accordingly."""
        payment = await self.payment_repo.get_for_update(payment_id)
        if payment is None:
            raise PaymentNotFoundError(f"Payment {payment_id} not found.")

        if payment.is_terminal:
            # A successful payment may need its linked service stage reconciled.
            # Other terminal states must never be changed by a retry.
            if payment.status == PaymentStatus.SUCCEEDED:
                if payment.rd_service_payment_id is not None:
                    await self._settle_rd_service_payment(
                        payment,
                        gateway_transaction_id or payment.gateway_transaction_id,
                    )
                elif payment.it_service_payment_id is not None:
                    await self._settle_it_service_payment(payment)

            return ConfirmPaymentResult(payment=payment, already_processed=True)

        verification = await self.gateway.verify(
            payment.merchant_ref, gateway_transaction_id or payment.gateway_transaction_id
        )
        if verification.merchant_ref != payment.merchant_ref:
            raise PaymentAmountMismatchError(
                "Gateway returned a different merchant reference."
            )

        gateway_status = (verification.gateway_status or "").upper()

        # A pending gateway transaction is not a failed transaction.
        if not verification.succeeded and gateway_status in {"PENDING", "PROCESSING"}:
            if payment.status == PaymentStatus.INITIATED:
                payment.mark_pending(verification.gateway_transaction_id)

            payment.gateway_status = verification.gateway_status
            payment.raw_response = verification.raw
            saved = await self.payment_repo.update(payment)

            return ConfirmPaymentResult(payment=saved)

        if verification.succeeded:
            self._assert_amount_matches(payment, verification.amount)
            if verification.currency != payment.currency:
                raise PaymentAmountMismatchError(
                    f"Gateway reported {verification.currency.value}, expected {payment.currency.value}."
                )

            payment.mark_succeeded(verification.gateway_transaction_id or payment.merchant_ref, raw=verification.raw)
            payment.gateway_status = verification.gateway_status
            saved = await self.payment_repo.update(payment)

            if saved.rd_service_payment_id is not None:
                await self._settle_rd_service_payment(saved, verification.gateway_transaction_id)
            elif saved.it_service_payment_id is not None:
                await self._settle_it_service_payment(saved)
            elif saved.counseling_booking_id is not None:
                if self.counseling_booking_repo is None:
                    raise PaymentNotFoundError("Counselling booking repository is unavailable.")
                booking = await self.counseling_booking_repo.get_by_id(saved.counseling_booking_id)
                if booking is None:
                    raise PaymentNotFoundError("Counselling booking for this payment was not found.")
                booking.payment_status = "paid"
                await self.counseling_booking_repo.update(booking)
            elif saved.consultancy_request_id is not None:
                await self._settle_consultancy_request(saved)
            elif saved.guest_course_order_id is not None:
                await self._settle_guest_course_order(saved)
            else:
                await self._activate_enrollment(saved)

            # Guest IT Services and R&D payments must not publish course/counseling events.
            if (
                saved.it_service_payment_id is None
                and saved.rd_service_payment_id is None
                and saved.guest_course_order_id is None
            ):
                await self.event_bus.publish(
                    PaymentSucceededEvent(
                        payment_uuid=saved.uuid or "",
                        enrollment_id=saved.enrollment_id,
                        counseling_booking_id=saved.counseling_booking_id,
                        consultancy_request_id=saved.consultancy_request_id,
                        user_id=saved.user_id,
                        amount=str(saved.amount),
                        currency=saved.currency.value,
                    )
                )
            return ConfirmPaymentResult(payment=saved)

        if gateway_status == "CANCELLED":
            payment.mark_cancelled()
            payment.gateway_status = verification.gateway_status
            payment.raw_response = verification.raw
            saved = await self.payment_repo.update(payment)
            if saved.rd_service_payment_id is not None:
                await self._mark_rd_service_payment_failed(saved)
            elif saved.it_service_payment_id is not None:
                await self._mark_it_service_payment_failed(saved)
            elif saved.consultancy_request_id is not None:
                await self._mark_consultancy_request_failed(saved)
            return ConfirmPaymentResult(payment=saved)

        payment.mark_failed(code=verification.failure_code, reason=verification.failure_reason, raw=verification.raw)
        payment.gateway_status = verification.gateway_status
        saved = await self.payment_repo.update(payment)
        if saved.rd_service_payment_id is not None:
            await self._mark_rd_service_payment_failed(saved)
        elif saved.it_service_payment_id is not None:
            await self._mark_it_service_payment_failed(saved)
        elif saved.consultancy_request_id is not None:
            await self._mark_consultancy_request_failed(saved)
        elif saved.guest_course_order_id is None:
            await self.event_bus.publish(
                PaymentFailedEvent(
                    payment_uuid=saved.uuid or "",
                    enrollment_id=saved.enrollment_id,
                    counseling_booking_id=saved.counseling_booking_id,
                    consultancy_request_id=saved.consultancy_request_id,
                    user_id=saved.user_id,
                    failure_code=saved.failure_code,
                )
            )
        return ConfirmPaymentResult(payment=saved)

    async def _settle_guest_course_order(self, payment: Payment) -> None:
        """Mark a verified guest course payment ready for secure account claim.

        Enrollment is deliberately deferred until the guest proves ownership
        of the checkout email and claims the order.
        """
        session = getattr(self.payment_repo, "session", None)
        if session is None:
            raise PaymentNotFoundError("Guest course order payment session is unavailable.")

        order = await session.scalar(
            select(GuestCourseOrderModel)
            .where(GuestCourseOrderModel.id == payment.guest_course_order_id)
            .with_for_update()
        )
        if order is None:
            raise PaymentNotFoundError("Guest course order for this payment was not found.")

        if order.status == "claim_pending":
            # Idempotent protection if an order was already marked paid.
            if order.total_amount != payment.amount or order.currency != payment.currency.value:
                raise PaymentAmountMismatchError(
                    "Guest course order amount or currency does not match the payment."
                )
            return

        if order.status != "pending":
            raise PaymentNotFoundError(
                f"Guest course order cannot be settled from status '{order.status}'."
            )

        if order.total_amount != payment.amount:
            raise PaymentAmountMismatchError(
                f"Guest course order total {order.total_amount} does not match payment {payment.amount}."
            )

        if order.currency != payment.currency.value:
            raise PaymentAmountMismatchError(
                f"Guest course order currency {order.currency} does not match payment {payment.currency.value}."
            )

        order.status = "claim_pending"
        order.paid_at = datetime.now(UTC)
        await session.flush()

    async def _settle_consultancy_request(self, payment: Payment) -> None:
        session = getattr(self.payment_repo, "session", None)
        if session is None:
            raise PaymentNotFoundError("Consultancy payment session is unavailable.")
        item = await session.scalar(
            select(ConsultancyRequestModel)
            .where(
                ConsultancyRequestModel.id == payment.consultancy_request_id,
                ConsultancyRequestModel.deleted_at.is_(None),
            )
            .with_for_update()
        )
        if item is None:
            raise PaymentNotFoundError("Consultancy request for this payment was not found.")
        if item.payment_type != "paid" or item.status != "awaiting_payment":
            raise PaymentNotFoundError("This Consultancy request is no longer awaiting payment.")
        item.payment_status = "paid"
        item.status = "in_progress"
        item.status_changed_at = datetime.now(UTC)
        item.history = (item.history or []) + [{
            "status": "in_progress",
            "payment_status": "paid",
            "actor": "payment_gateway",
            "payment_uuid": payment.uuid,
            "at": datetime.now(UTC).isoformat(),
        }]
        await session.flush()

    async def _mark_consultancy_request_failed(self, payment: Payment) -> None:
        session = getattr(self.payment_repo, "session", None)
        if session is None:
            raise PaymentNotFoundError("Consultancy payment session is unavailable.")
        item = await session.scalar(
            select(ConsultancyRequestModel)
            .where(
                ConsultancyRequestModel.id == payment.consultancy_request_id,
                ConsultancyRequestModel.deleted_at.is_(None),
            )
            .with_for_update()
        )
        if item is not None and item.payment_status == "unpaid":
            item.payment_status = "failed"
            item.history = (item.history or []) + [{
                "status": item.status,
                "payment_status": "failed",
                "actor": "payment_gateway",
                "payment_uuid": payment.uuid,
                "at": datetime.now(UTC).isoformat(),
            }]
            await session.flush()

    async def _settle_it_service_payment(self, payment: Payment) -> None:
        if self.it_service_repo is None:
            raise PaymentNotFoundError("IT Services payment repository is unavailable.")

        stage = await self.it_service_repo.get_payment_by_id(
            payment.it_service_payment_id, for_update=True
        )
        if stage is None:
            raise PaymentNotFoundError("IT Services stage payment was not found.")

        if stage.payment_status in {"rejected", "refunded"}:
            raise PaymentNotFoundError("This IT Services stage payment cannot be settled.")

        expected_transaction_id = (
            payment.gateway_transaction_id or payment.merchant_ref
        )
        needs_sync = (
            stage.payment_status != "succeeded"
            or getattr(stage, "paid_at", None) is None
            or stage.provider_transaction_id != expected_transaction_id
        )
        if needs_sync:
            stage.payment_status = "succeeded"
            if getattr(stage, "paid_at", None) is None:
                stage.paid_at = datetime.now(UTC)
            stage.provider_transaction_id = expected_transaction_id
            await self.it_service_repo.update_payment(stage)

        if stage.payment_stage == "advance":
            quotation = await self.it_service_repo.get_quotation_by_id(
                stage.quotation_id
            )
            if quotation is None:
                raise PaymentNotFoundError("IT Services quotation was not found.")

            request = await self.it_service_repo.get_request_by_id(
                quotation.request_id
            )
            if request is None:
                raise PaymentNotFoundError("IT Services request was not found.")

            # Only the valid quoted -> in_progress transition is automatic.
            if request.status == "quoted":
                request.status = "in_progress"
                request.status_changed_at = datetime.now(UTC)
                await self.it_service_repo.update(request)

    async def _mark_it_service_payment_failed(self, payment: Payment) -> None:
        if self.it_service_repo is None:
            raise PaymentNotFoundError("IT Services payment repository is unavailable.")

        stage = await self.it_service_repo.get_payment_by_id(
            payment.it_service_payment_id, for_update=True
        )
        if stage is None:
            raise PaymentNotFoundError("IT Services stage payment was not found.")

        if stage.payment_status not in {"succeeded", "refunded", "rejected"}:
            stage.payment_status = "failed"
            await self.it_service_repo.update_payment(stage)

    async def _settle_rd_service_payment(self, payment: Payment, provider_transaction_id: str | None = None) -> None:
        if self.rd_service_repo is None:
            raise PaymentNotFoundError("R&D Services payment repository is unavailable.")

        stage = await self.rd_service_repo.get_payment_by_id(
            payment.rd_service_payment_id, for_update=True
        )
        if stage is None:
            raise PaymentNotFoundError("R&D Services stage payment was not found.")
        if stage.payment_status in {"rejected", "refunded"}:
            raise PaymentNotFoundError("This R&D Services stage payment cannot be settled.")

        expected_transaction_id = (
            provider_transaction_id
            or payment.gateway_transaction_id
            or payment.merchant_ref
        )
        needs_sync = (
            stage.payment_status != "succeeded"
            or getattr(stage, "paid_at", None) is None
            or stage.provider_transaction_id != expected_transaction_id
        )
        if needs_sync:
            stage.payment_status = "succeeded"
            if getattr(stage, "paid_at", None) is None:
                stage.paid_at = datetime.now(UTC)
            stage.provider_transaction_id = expected_transaction_id
            await self.rd_service_repo.update_payment(stage)

        if stage.payment_stage == "advance":
            quotation = await self.rd_service_repo.get_quotation_by_id(stage.quotation_id)
            if quotation is None:
                raise PaymentNotFoundError("R&D Services quotation was not found.")
            request = await self.rd_service_repo.get_request_by_id(quotation.request_id)
            if request is None:
                raise PaymentNotFoundError("R&D Services request was not found.")
            if request.status == "quoted":
                request.status = "in_progress"
                request.status_changed_at = datetime.now(UTC)
                await self.rd_service_repo.update_request(request)
                request.status_changed_at = datetime.now(UTC)

    async def _mark_rd_service_payment_failed(self, payment: Payment) -> None:
        if self.rd_service_repo is None:
            raise PaymentNotFoundError("R&D Services payment repository is unavailable.")

        stage = await self.rd_service_repo.get_payment_by_id(
            payment.rd_service_payment_id, for_update=True
        )
        if stage is None:
            raise PaymentNotFoundError("R&D Services stage payment was not found.")
        if stage.payment_status not in {"succeeded", "refunded", "rejected"}:
            stage.payment_status = "failed"
            await self.rd_service_repo.update_payment(stage)

    @staticmethod
    def _assert_amount_matches(payment: Payment, reported: Decimal) -> None:
        """Refuse to activate anything when the gateway's amount differs.

        A mismatch means either a tampered callback or a genuine gateway
        discrepancy. Neither is a reason to grant course access.
        """
        if reported != payment.amount:
            raise PaymentAmountMismatchError(
                f"Gateway reported {reported} for '{payment.merchant_ref}', expected {payment.amount}."
            )

    async def _activate_enrollment(self, payment: Payment) -> None:
        enrollment = await self.enrollment_repo.get_by_id(payment.enrollment_id)
        if enrollment is None:
            logger.error("Payment %s succeeded but enrollment %s is missing", payment.uuid, payment.enrollment_id)
            return

        enrollment.payment_status = EnrollmentPaymentStatus.PAID
        enrollment.activate()
        await self.enrollment_repo.update(enrollment)


__all__ = ["ConfirmPaymentResult", "ConfirmPaymentUseCase", "PaymentStatus"]


