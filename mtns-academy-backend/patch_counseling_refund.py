from pathlib import Path
import re

def read(path):
    return Path(path).read_text(encoding="utf-8")

def write(path, content):
    Path(path).write_text(content, encoding="utf-8", newline="\n")
    print("PATCHED:", path)

# ---------------------------------------------------------
# Payment repository interface: lookup by counselling booking
# ---------------------------------------------------------
p = "app/modules/payment/domain/interfaces.py"
s = read(p)

anchor = '''    @abstractmethod
    async def get_by_merchant_ref(self, merchant_ref: str) -> Payment | None:
        pass
'''
addition = anchor + '''
    @abstractmethod
    async def get_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        """Return the payment associated with a counselling booking."""
        pass
'''
if "get_by_counseling_booking_id" not in s:
    assert anchor in s, "Payment interface insertion point not found"
    s = s.replace(anchor, addition, 1)
    write(p, s)

# ---------------------------------------------------------
# SQLAlchemy payment repository implementation
# ---------------------------------------------------------
p = "app/modules/payment/infrastructure/persistence/repository.py"
s = read(p)

anchor = '''    async def get_by_idempotency_key(self, key: str) -> Payment | None:
'''
method = '''    async def get_by_counseling_booking_id(self, booking_id: int) -> Payment | None:
        stmt = (
            select(PaymentModel)
            .where(PaymentModel.counseling_booking_id == booking_id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        orm = (await self.session.execute(stmt)).scalar_one_or_none()
        return map_payment_to_domain(orm) if orm else None

'''
if "async def get_by_counseling_booking_id" not in s:
    assert anchor in s, "Payment repository insertion point not found"
    s = s.replace(anchor, method + anchor, 1)
    write(p, s)

# ---------------------------------------------------------
# Refund use case: course + counselling support
# ---------------------------------------------------------
p = "app/modules/payment/use_cases/refund_payment.py"

refund_source = '''"""Returning money and updating the access purchased by a payment."""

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
    ) -> None:
        self.payment_repo = payment_repo
        self.refund_repo = refund_repo
        self.enrollment_repo = enrollment_repo
        self.gateway = gateway
        self.event_bus = event_bus
        self.counseling_booking_repo = counseling_booking_repo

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
                enrollment_id=saved_payment.enrollment_id,
                counseling_booking_id=saved_payment.counseling_booking_id,
            )
        )
        return RefundPaymentResult(refund=saved_refund, payment=saved_payment)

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
'''
write(p, refund_source)

# ---------------------------------------------------------
# Payment dependency: inject counselling booking repository
# ---------------------------------------------------------
p = "app/modules/payment/api/dependencies.py"
s = read(p)

old = '''async def get_refund_use_case(
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    refund_repo: IRefundRepository = Depends(get_refund_repo),
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> RefundPaymentUseCase:
    return RefundPaymentUseCase(
        payment_repo=payment_repo,
        refund_repo=refund_repo,
        enrollment_repo=enrollment_repo,
        gateway=default_gateway(),
        event_bus=event_bus,
    )
'''
new = '''async def get_refund_use_case(
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    refund_repo: IRefundRepository = Depends(get_refund_repo),
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    event_bus: IEventBus = Depends(get_event_bus),
    counseling_booking_repo=Depends(get_counseling_booking_repo),
) -> RefundPaymentUseCase:
    return RefundPaymentUseCase(
        payment_repo=payment_repo,
        refund_repo=refund_repo,
        enrollment_repo=enrollment_repo,
        gateway=default_gateway(),
        event_bus=event_bus,
        counseling_booking_repo=counseling_booking_repo,
    )
'''
if "counseling_booking_repo=Depends(get_counseling_booking_repo)" not in s[s.find("async def get_refund_use_case"):s.find("async def get_reconcile_use_case")]:
    assert old in s, "Refund dependency block did not match"
    s = s.replace(old, new, 1)
    write(p, s)

# ---------------------------------------------------------
# Counselling dependencies: inject payment lookup + refund use case
# ---------------------------------------------------------
p = "app/modules/counseling/api/dependencies.py"
s = read(p)

if "from app.modules.payment.api.dependencies import" not in s:
    s = s.replace(
        "from app.modules.counseling.use_cases.reject_booking import RejectBookingUseCase\n",
        "from app.modules.counseling.use_cases.reject_booking import RejectBookingUseCase\n"
        "from app.modules.payment.api.dependencies import get_payment_repo, get_refund_use_case\n"
        "from app.modules.payment.domain.interfaces import IPaymentRepository\n"
        "from app.modules.payment.use_cases.refund_payment import RefundPaymentUseCase\n",
        1,
    )

old = '''async def get_reject_booking_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    event_bus: IEventBus = Depends(get_event_bus),
) -> RejectBookingUseCase:
    return RejectBookingUseCase(booking_repo=booking_repo, slot_repo=slot_repo, event_bus=event_bus)
'''
new = '''async def get_reject_booking_use_case(
    booking_repo: ICounselingBookingRepository = Depends(get_booking_repo),
    slot_repo: ICounselingSlotRepository = Depends(get_slot_repo),
    event_bus: IEventBus = Depends(get_event_bus),
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    refund_use_case: RefundPaymentUseCase = Depends(get_refund_use_case),
) -> RejectBookingUseCase:
    return RejectBookingUseCase(
        booking_repo=booking_repo,
        slot_repo=slot_repo,
        event_bus=event_bus,
        payment_repo=payment_repo,
        refund_use_case=refund_use_case,
    )
'''
assert old in s, "Reject dependency block did not match"
s = s.replace(old, new, 1)
write(p, s)

# ---------------------------------------------------------
# Reject booking use case: refund paid payment-first booking
# ---------------------------------------------------------
p = "app/modules/counseling/use_cases/reject_booking.py"

reject_source = '''from decimal import Decimal

from app.core.event_bus import IEventBus
from app.modules.counseling.cqrs.command import RejectBookingCommand
from app.modules.counseling.cqrs.result import RejectBookingResult
from app.modules.counseling.domain.events import CounselingBookingRejectedEvent
from app.modules.counseling.domain.exceptions import BookingNotFoundError, NotSlotOwnerError, SlotNotFoundError
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository, ICounselingSlotRepository
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.payment.use_cases.refund_payment import RefundPaymentCommand, RefundPaymentUseCase


class RejectBookingUseCase:
    def __init__(
        self,
        booking_repo: ICounselingBookingRepository,
        slot_repo: ICounselingSlotRepository,
        event_bus: IEventBus,
        payment_repo: IPaymentRepository,
        refund_use_case: RefundPaymentUseCase,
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
            payment = await self.payment_repo.get_by_counseling_booking_id(
                updated_booking.id
            )
            if payment is None or payment.uuid is None:
                updated_booking.payment_status = "refund_failed"
                updated_booking = await self.booking_repo.update(updated_booking)
            else:
                await self.refund_use_case.execute(
                    RefundPaymentCommand(
                        payment_uuid=payment.uuid,
                        amount=payment.amount,
                        requested_by=command.current_user_id,
                        reason="Full refund because the instructor rejected the counselling booking.",
                    )
                )
                updated_booking = (
                    await self.booking_repo.get_by_uuid(command.uuid)
                    or updated_booking
                )

        return RejectBookingResult(booking=updated_booking)
'''
write(p, reject_source)

# ---------------------------------------------------------
# Fake checkout: inject the counselling repository used by confirm
# ---------------------------------------------------------
p = "app/modules/payment/api/public_router.py"
s = read(p)

if "async def fake_checkout(" in s:
    start = s.index("async def fake_checkout(")
    end = s.find("\n):", start)
    if end == -1:
        end = s.find("\n):", start)
    signature = s[start:end + 3]
    if "counseling_booking_repo" not in signature:
        if "event_bus=Depends(get_event_bus)," not in signature:
            raise RuntimeError("Could not locate fake checkout event_bus dependency")
        signature_new = signature.replace(
            "event_bus=Depends(get_event_bus),",
            "event_bus=Depends(get_event_bus),\n    counseling_booking_repo=Depends(get_counseling_booking_repo),",
            1,
        )
        s = s[:start] + signature_new + s[end + 3:]
        write(p, s)
else:
    raise RuntimeError("fake_checkout endpoint not found")

# Ensure the dependency is imported by public_router.
if "get_counseling_booking_repo" not in s[:s.find("router =")]:
    import_anchor = "from app.modules.payment.api.dependencies import ("
    if import_anchor in s:
        pos = s.index(import_anchor)
        close = s.index(")", pos)
        block = s[pos:close]
        if "get_counseling_booking_repo" not in block:
            s = s[:close] + "\n    get_counseling_booking_repo," + s[close:]
            write(p, s)
    elif "from app.modules.payment.api.dependencies import get_counseling_booking_repo" not in s:
        s = "from app.modules.payment.api.dependencies import get_counseling_booking_repo\n" + s
        write(p, s)

# ---------------------------------------------------------
# Correct refund API description
# ---------------------------------------------------------
p = "app/modules/payment/api/router.py"
s = read(p)
s = s.replace(
    '"""Return money. A full refund also cancels the enrollment it bought."""',
    '"""Return money and update the associated course enrollment or counselling booking."""',
)
write(p, s)

print("\\nPATCH SCRIPT COMPLETED")
