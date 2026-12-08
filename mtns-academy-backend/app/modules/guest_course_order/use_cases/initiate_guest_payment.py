import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from app.core.money import Currency
from app.modules.guest_course_order.infrastructure.persistence.repository import (
    SQLAlchemyGuestCourseOrderRepository,
)
from app.modules.payment.domain.entities import Payment
from app.modules.payment.domain.exceptions import (
    PaymentNotFoundError,
    PaymentNotPayableError,
)
from app.modules.payment.domain.gateway import IPaymentGateway, PaymentInitiation
from app.modules.payment.domain.interfaces import IPaymentRepository


@dataclass(frozen=True, slots=True)
class InitiateGuestCoursePaymentCommand:
    order_uuid: str


@dataclass(frozen=True, slots=True)
class InitiateGuestCoursePaymentResult:
    order_uuid: str
    payment_uuid: str
    course_name: str
    amount: Decimal
    currency: str
    redirect_url: str
    reused: bool = False


class InitiateGuestCoursePaymentUseCase:
    """Initiate checkout through the configured shared payment gateway."""

    def __init__(
        self,
        order_repo: SQLAlchemyGuestCourseOrderRepository,
        payment_repo: IPaymentRepository,
        gateway: IPaymentGateway,
    ) -> None:
        self.order_repo = order_repo
        self.payment_repo = payment_repo
        self.gateway = gateway

    async def execute(
        self, command: InitiateGuestCoursePaymentCommand
    ) -> InitiateGuestCoursePaymentResult:
        raw_uuid = command.order_uuid.strip()
        if not raw_uuid or len(raw_uuid) > 64:
            raise PaymentNotFoundError("Guest course order was not found.")

        order = await self.order_repo.get_by_uuid_for_update(raw_uuid)
        if order is None:
            raise PaymentNotFoundError("Guest course order was not found.")

        now = datetime.now(UTC)

        if order.status == "claim_pending":
            raise PaymentNotPayableError(
                "This course order has already been paid. Complete account claim."
            )

        if order.status != "pending":
            raise PaymentNotPayableError("This guest course order is not payable.")

        if order.expires_at <= now:
            raise PaymentNotPayableError("This guest course checkout has expired.")

        amount = Decimal(str(order.total_amount)).quantize(Decimal("0.01"))
        if amount <= Decimal("0.00"):
            raise PaymentNotPayableError("This order does not require paid checkout.")

        currency = Currency(order.currency)

        existing = await self.payment_repo.get_by_guest_course_order_id(order.id)
        if existing is not None:
            existing_status = getattr(existing.status, "value", existing.status)
            existing_status = str(existing_status).lower()

            if existing_status == "succeeded":
                raise PaymentNotPayableError(
                    "This course order has already been paid."
                )

            if existing_status in ("initiated", "pending"):
                if existing.redirect_url:
                    if (
                        existing.amount != amount
                        or existing.currency != currency
                        or existing.provider != self.gateway.provider
                    ):
                        raise PaymentNotPayableError(
                            "Existing checkout does not match this order."
                        )
                    return self._result(order, existing, True)

                raise PaymentNotPayableError(
                    "A payment attempt is already being processed. Please retry shortly."
                )

            if existing_status not in ("failed", "cancelled"):
                raise PaymentNotPayableError(
                    "This order cannot start another payment attempt."
                )

        merchant_ref = f"MTNS-COURSE-{secrets.token_hex(12).upper()}"
        idempotency_key = hashlib.sha256(
            f"guest-course|{order.id}|{merchant_ref}".encode("utf-8")
        ).hexdigest()

        gateway_result = await self.gateway.initiate(
            PaymentInitiation(
                merchant_ref=merchant_ref,
                amount=amount,
                currency=currency,
                customer_email=order.guest_email,
                customer_name=order.guest_name,
                customer_phone=order.guest_phone or None,
                description=f"Course enrollment: {order.course_name}",
            )
        )

        if not gateway_result.redirect_url:
            raise PaymentNotPayableError(
                "Payment gateway did not return a checkout URL."
            )

        payment = Payment(
            enrollment_id=None,
            counseling_booking_id=None,
            user_id=None,
            provider=self.gateway.provider,
            currency=currency,
            amount=amount,
            idempotency_key=idempotency_key,
            merchant_ref=merchant_ref,
            guest_course_order_id=order.id,
        )
        payment.redirect_url = gateway_result.redirect_url
        payment.gateway_transaction_id = gateway_result.gateway_transaction_id
        payment.gateway_status = gateway_result.gateway_status

        saved = await self.payment_repo.create(payment)
        return self._result(order, saved, False)

    @staticmethod
    def _result(order, payment, reused: bool):
        return InitiateGuestCoursePaymentResult(
            order_uuid=str(order.uuid),
            payment_uuid=str(payment.uuid or ""),
            course_name=order.course_name,
            amount=Decimal(str(payment.amount)),
            currency=order.currency,
            redirect_url=payment.redirect_url,
            reused=reused,
        )
