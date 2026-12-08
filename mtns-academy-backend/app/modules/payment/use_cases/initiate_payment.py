"""Opening a payment against a gateway."""

import hashlib
import secrets
import uuid

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select

from app.core.event_bus import IEventBus
from app.core.money import Currency
from app.modules.course_enrollment.domain.entities import (
    EnrollmentStatus,
    PaymentStatus as EnrollmentPaymentStatus,
    PaymentType,
)
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.payment.domain.entities import Payment, PaymentProvider
from app.modules.payment.domain.events import PaymentInitiatedEvent
from app.modules.payment.domain.exceptions import (
    PaymentNotFoundError,
    PaymentNotPayableError,
)
from app.modules.payment.domain.gateway import IPaymentGateway, PaymentInitiation
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.consultancy.infrastructure.persistence.models import ConsultancyRequestModel


@dataclass(frozen=True)
class InitiatePaymentCommand:
    enrollment_uuid: str | None = None
    user_id: int = 0
    provider: PaymentProvider = PaymentProvider.SSLCOMMERZ
    idempotency_key: str | None = None
    counseling_booking_uuid: str | None = None
    consultancy_request_uuid: str | None = None


@dataclass(frozen=True)
class InitiatePaymentResult:
    payment: Payment
    redirect_url: str
    reused: bool = False


class InitiatePaymentUseCase:
    def __init__(
        self,
        payment_repo: IPaymentRepository,
        enrollment_repo: ICourseEnrollmentRepository,
        user_repo: IUserRepository,
        gateway: IPaymentGateway,
        event_bus: IEventBus,
        counseling_booking_repo=None,
        counseling_slot_repo=None,
    ) -> None:
        self.payment_repo = payment_repo
        self.enrollment_repo = enrollment_repo
        self.user_repo = user_repo
        self.gateway = gateway
        self.event_bus = event_bus
        self.counseling_booking_repo = counseling_booking_repo
        self.counseling_slot_repo = counseling_slot_repo

    async def execute(self, command: InitiatePaymentCommand) -> InitiatePaymentResult:
        is_counseling = bool(command.counseling_booking_uuid)
        is_consultancy = bool(command.consultancy_request_uuid)
        target_count = sum((bool(command.enrollment_uuid), is_counseling, is_consultancy))
        if target_count != 1:
            raise PaymentNotPayableError("Provide exactly one payment target.")

        enrollment = None
        booking = None
        slot = None

        if is_counseling:
            if not self.counseling_booking_repo or not self.counseling_slot_repo:
                raise PaymentNotPayableError("Counselling payment is not configured.")
            booking = await self.counseling_booking_repo.get_by_uuid(command.counseling_booking_uuid)
            if booking is None or booking.student_id != command.user_id:
                raise PaymentNotFoundError("Counselling booking not found.")
            slot = await self.counseling_slot_repo.get_by_id(booking.slot_id)
            if slot is None:
                raise PaymentNotFoundError("Counselling slot not found.")
            if booking.status.value not in ("pending", "approved"):
                raise PaymentNotPayableError("This counselling booking is not payable.")
            if booking.payment_status != "unpaid":
                raise PaymentNotPayableError("This counselling booking has already been paid or is not payable.")
            if booking.payment_flow == "approval_first" and booking.status.value != "approved":
                raise PaymentNotPayableError("Instructor approval is required before payment.")
            amount = slot.price or Decimal("0.00")
            if amount <= Decimal("0.00") or booking.payment_status == "not_required":
                raise PaymentNotPayableError("This free counselling booking does not require gateway payment.")
            currency = Currency(slot.currency or Currency.BDT.value)
            target_id = booking.id
            target_uuid = command.counseling_booking_uuid
            description = f"Counselling session - {slot.package_name or 'Counselling'}"
        elif not is_consultancy:
            enrollment = await self.enrollment_repo.get_by_uuid(command.enrollment_uuid)
            if enrollment is None or enrollment.student_id != command.user_id:
                raise PaymentNotFoundError("Enrollment not found.")
            amount = enrollment.total_amount or Decimal("0.00")
            if (
                enrollment.enrollment_status != EnrollmentStatus.PENDING
                or enrollment.payment_status not in (EnrollmentPaymentStatus.PENDING, EnrollmentPaymentStatus.FAILED)
                or enrollment.payment_type == PaymentType.FREE
                or amount <= Decimal("0.00")
            ):
                raise PaymentNotPayableError("This enrollment is not eligible for payment.")
            currency = Currency(enrollment.currency or Currency.BDT.value)
            target_id = enrollment.id
            target_uuid = command.enrollment_uuid
            description = "Course enrolment"

        else:
            session = getattr(self.payment_repo, "session", None)
            if session is None:
                raise PaymentNotPayableError("Consultancy payment is not configured.")
            consultancy_request = await session.scalar(
                select(ConsultancyRequestModel)
                .where(
                    ConsultancyRequestModel.uuid == uuid.UUID(command.consultancy_request_uuid),
                    ConsultancyRequestModel.student_id == command.user_id,
                    ConsultancyRequestModel.deleted_at.is_(None),
                )
                .with_for_update()
            )
            if consultancy_request is None:
                raise PaymentNotFoundError("Consultancy request not found.")
            if (
                consultancy_request.status != "awaiting_payment"
                or consultancy_request.payment_type != "paid"
                or consultancy_request.payment_status not in ("unpaid", "failed")
            ):
                raise PaymentNotPayableError("This Consultancy request is not payable.")
            amount = Decimal(str(consultancy_request.approved_amount or "0.00"))
            if amount <= Decimal("0.00"):
                raise PaymentNotPayableError("The approved Consultancy amount must be greater than zero.")
            currency = Currency(consultancy_request.currency or Currency.BDT.value)
            target_id = consultancy_request.id
            target_uuid = command.consultancy_request_uuid
            description = f"Consultancy service - {consultancy_request.subject}"

        target_kind = "consultancy" if is_consultancy else "counseling" if is_counseling else "course"
        key = command.idempotency_key or hashlib.sha256(
            f"{target_kind}|{target_uuid}|{amount}|{command.provider.value}".encode()
        ).hexdigest()

        existing = await self.payment_repo.get_by_idempotency_key(key)
        if existing is not None:
            same_target = (
                existing.consultancy_request_id == target_id if is_consultancy
                else existing.counseling_booking_id == target_id if is_counseling
                else existing.enrollment_id == target_id
            )
            if existing.user_id != command.user_id or not same_target or existing.provider != command.provider:
                raise PaymentNotFoundError("Payment request not found.")
            if existing.redirect_url and existing.status.value in ("initiated", "pending"):
                return InitiatePaymentResult(existing, existing.redirect_url, True)
            raise PaymentNotPayableError("This payment attempt has already been processed.")

        user = await self.user_repo.get_by_id(command.user_id)
        if user is None:
            raise PaymentNotFoundError("User not found.")

        merchant_ref = self._merchant_ref()
        payment = Payment(
            enrollment_id=enrollment.id if enrollment else None,
            counseling_booking_id=booking.id if booking else None,
            consultancy_request_id=consultancy_request.id if is_consultancy else None,
            user_id=command.user_id,
            provider=command.provider,
            currency=currency,
            amount=amount,
            idempotency_key=key,
            merchant_ref=merchant_ref,
        )

        result = await self.gateway.initiate(
            PaymentInitiation(
                merchant_ref=merchant_ref,
                amount=amount,
                currency=currency,
                customer_email=user.email.value,
                customer_name=f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username,
                customer_phone=user.phone_number.value if user.phone_number else None,
                description=description,
            )
        )
        payment.redirect_url = result.redirect_url
        payment.gateway_transaction_id = result.gateway_transaction_id
        payment.gateway_status = result.gateway_status
        saved = await self.payment_repo.create(payment)

        await self.event_bus.publish(
            PaymentInitiatedEvent(
                payment_uuid=saved.uuid or "",
                enrollment_id=saved.enrollment_id,
                counseling_booking_id=saved.counseling_booking_id,
                consultancy_request_id=saved.consultancy_request_id,
                user_id=saved.user_id,
                provider=saved.provider.value,
            )
        )
        return InitiatePaymentResult(saved, result.redirect_url)

    @staticmethod
    def _merchant_ref() -> str:
        return f"MTNS-{secrets.token_hex(12).upper()}"

    @staticmethod
    def _derive_key(target_uuid: str, amount: Decimal, provider: PaymentProvider) -> str:
        return hashlib.sha256(f"{target_uuid}|{amount}|{provider.value}".encode()).hexdigest()

