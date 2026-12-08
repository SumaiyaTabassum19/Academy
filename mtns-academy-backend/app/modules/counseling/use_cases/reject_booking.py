from decimal import Decimal

from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import RejectBookingCommand
from app.modules.counseling.cqrs.result import RejectBookingResult
from app.modules.counseling.domain.events import CounselingBookingRejectedEvent
from app.modules.counseling.domain.exceptions import BookingNotFoundError, NotSlotOwnerError, SlotNotFoundError
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.payment.domain.exceptions import PaymentNotRefundableError
from app.modules.payment.use_cases.refund_payment import RefundPaymentCommand, RefundPaymentUseCase


class RejectBookingUseCase:
    def __init__(
        self,
        booking_repo: ICounselingBookingRepository,
        slot_repo: ICounselingSlotRepository,
        event_bus: IEventBus,
        payment_repo: IPaymentRepository | None = None,
        refund_use_case: RefundPaymentUseCase | None = None,
    ) -> None:
        self.booking_repo = booking_repo
        self.slot_repo = slot_repo
        self.event_bus = event_bus
        self.payment_repo = payment_repo
        self.refund_use_case = refund_use_case

    async def execute(self, command: RejectBookingCommand) -> RejectBookingResult:
        booking = await self.booking_repo.get_by_uuid(command.uuid)
        if not booking:
            raise BookingNotFoundError(f"Booking with uuid '{command.uuid}' not found.")

        slot = await self.slot_repo.get_by_id(booking.slot_id)
        if not slot:
            raise SlotNotFoundError(f"Slot with id '{booking.slot_id}' not found.")

        if not command.is_superuser and slot.instructor_id != command.current_user_id:
            raise NotSlotOwnerError(
                "Only the owning instructor or a superuser may reject this booking."
            )

        should_refund = (
            booking.payment_flow == "payment_first"
            and booking.payment_status == "paid"
        )

        if should_refund and (
            self.payment_repo is None or self.refund_use_case is None
        ):
            raise RuntimeError(
                "Payment repository and refund use case are required "
                "to reject a paid payment-first booking."
            )

        booking.reject()
        slot.release()

        if should_refund:
            # Persist the rejection and refund obligation before contacting the
            # external gateway. The refund use case updates this status again.
            booking.payment_status = "refund_pending"

        updated_booking = await self.booking_repo.update(booking)
        updated_slot = await self.slot_repo.update(slot)

        await self.event_bus.publish(
            CounselingBookingRejectedEvent(
                booking_uuid=updated_booking.uuid or "",
                slot_uuid=updated_slot.uuid or "",
                student_id=updated_booking.student_id,
                instructor_id=updated_slot.instructor_id,
            )
        )

        if should_refund:
            payment = await self.payment_repo.get_refundable_by_counseling_booking_id(
                updated_booking.id
            )
            if payment is None or payment.uuid is None:
                updated_booking.payment_status = "refund_failed"
                updated_booking = await self.booking_repo.update(updated_booking)
            else:
                try:
                    await self.refund_use_case.execute(
                        RefundPaymentCommand(
                            payment_uuid=payment.uuid,
                            amount=payment.amount,
                            requested_by=command.current_user_id,
                            reason="Full refund because the instructor rejected the counselling booking.",
                        )
                    )
                except PaymentNotRefundableError:
                    # A previous refund may still be unresolved. Keep the
                    # rejection and retain the refund obligation for review.
                    updated_booking.payment_status = "refund_pending"
                    updated_booking = await self.booking_repo.update(updated_booking)

                updated_booking = (
                    await self.booking_repo.get_by_uuid(command.uuid)
                    or updated_booking
                )

        return RejectBookingResult(booking=updated_booking)
