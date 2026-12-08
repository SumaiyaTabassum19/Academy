import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from app.core.money import Currency
from app.modules.payment.domain.entities import Payment, PaymentProvider
from app.modules.payment.domain.exceptions import (
    PaymentNotFoundError,
    PaymentNotPayableError,
)
from app.modules.payment.domain.gateway import IPaymentGateway, PaymentInitiation
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.rd_services.infrastructure.persistence.payment_repository import (
    SQLAlchemyRDServicePaymentRepository,
)


@dataclass(frozen=True)
class InitiateGuestRDServicePaymentCommand:
    tracking_token: str
    payment_stage: str


@dataclass(frozen=True)
class InitiateGuestRDServicePaymentResult:
    payment_uuid: str
    stage_payment_uuid: str
    payment_stage: str
    amount: Decimal
    currency: str
    redirect_url: str
    reused: bool = False


class InitiateGuestRDServicePaymentUseCase:
    """Start an SSLCommerz payment for a guest R&D Services quotation."""

    def __init__(
        self,
        rd_service_repo: SQLAlchemyRDServicePaymentRepository,
        payment_repo: IPaymentRepository,
        gateway: IPaymentGateway,
    ) -> None:
        self.rd_service_repo = rd_service_repo
        self.payment_repo = payment_repo
        self.gateway = gateway

    async def execute(
        self, command: InitiateGuestRDServicePaymentCommand
    ) -> InitiateGuestRDServicePaymentResult:
        raw_token = command.tracking_token.strip()
        stage = command.payment_stage.strip().lower()

        if not raw_token or len(raw_token) > 256:
            raise PaymentNotFoundError("Tracking link is invalid or expired.")

        if stage not in ("advance", "final"):
            raise PaymentNotPayableError("Invalid payment stage.")

        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        token = await self.rd_service_repo.get_tracking_token_by_hash(
            token_hash, for_update=True
        )
        now = datetime.now(timezone.utc)

        if token is None or (
            token.expires_at is not None and token.expires_at <= now
        ):
            raise PaymentNotFoundError("Tracking link is invalid or expired.")

        request = await self.rd_service_repo.get_request_by_id(token.request_id)
        if request is None:
            raise PaymentNotFoundError("Request not found.")

        # Legacy requests (user_id=None) keep their existing payment workflow.
        if request.user_id is not None and request.confirmation_sent_at is None:
            raise PaymentNotPayableError(
                "Payment is locked until the request confirmation is successfully delivered."
            )

        quotation = await self.rd_service_repo.get_latest_quotation(request.id)
        if quotation is None or quotation.status != "accepted":
            raise PaymentNotPayableError(
                "An accepted quotation is required before payment."
            )

        if quotation.validity_date is not None and quotation.validity_date <= now:
            raise PaymentNotPayableError("This quotation has expired.")

        if stage == "final":
            advance = await self.rd_service_repo.get_payment_by_stage(
                quotation.id, "advance", for_update=True
            )
            if advance is None or advance.payment_status != "succeeded":
                raise PaymentNotPayableError(
                    "Advance payment must be completed before final payment."
                )

        amount = (
            quotation.advance_amount
            if stage == "advance"
            else quotation.final_amount
        )
        amount = Decimal(amount or 0).quantize(Decimal("0.01"))

        if amount <= Decimal("0.00"):
            raise PaymentNotPayableError(
                "This payment stage does not require a payment."
            )

        stage_payment = await self.rd_service_repo.get_payment_by_stage(
            quotation.id, stage, for_update=True
        )

        if stage_payment is not None:
            if stage_payment.payment_status == "succeeded":
                raise PaymentNotPayableError(
                    "This payment stage has already been paid."
                )
            if stage_payment.payment_status in ("refunded", "rejected"):
                raise PaymentNotPayableError(
                    "This payment stage is no longer payable."
                )
            if stage_payment.provider != "sslcommerz":
                raise PaymentNotPayableError(
                    "This payment stage uses a different payment method."
                )

            existing = await self.payment_repo.get_by_rd_service_payment_id(
                stage_payment.id
            )
            if (
                stage_payment.payment_status == "initiated"
                and existing is not None
                and existing.redirect_url
                and existing.status.value in ("initiated", "pending")
            ):
                token.last_accessed_at = now
                await self.rd_service_repo.update_tracking_token(token)
                return self._result(stage_payment, existing, True)

            if stage_payment.payment_status not in ("pending", "failed"):
                raise PaymentNotPayableError(
                    "This payment stage is not available for another attempt."
                )
        else:
            stage_payment = await self.rd_service_repo.create_payment(
                quotation_id=quotation.id,
                payment_stage=stage,
                amount=amount,
                currency=quotation.currency or Currency.BDT.value,
                provider="sslcommerz",
                payment_status="pending",
            )

        merchant_ref = f"MTNS-RDS-{secrets.token_hex(12).upper()}"
        currency = Currency(quotation.currency or Currency.BDT.value)
        idempotency_key = hashlib.sha256(
            (
                f"rd-service|{stage_payment.id}|{merchant_ref}"
            ).encode("utf-8")
        ).hexdigest()

        customer_name = (request.name or "MTNS Customer").strip()
        customer_email = (request.email or "").strip()
        customer_phone = (request.phone or "").strip() or None

        if not customer_email:
            raise PaymentNotPayableError(
                "Customer email is required for gateway payment."
            )

        gateway_result = await self.gateway.initiate(
            PaymentInitiation(
                merchant_ref=merchant_ref,
                amount=amount,
                currency=currency,
                customer_email=customer_email,
                customer_name=customer_name,
                customer_phone=customer_phone,
                description=f"R&D Services {stage.title()} Payment",
            )
        )

        stage_payment.payment_status = "initiated"
        stage_payment.merchant_ref = merchant_ref
        await self.rd_service_repo.update_payment(stage_payment)

        payment = Payment(
            enrollment_id=None,
            counseling_booking_id=None,
            rd_service_payment_id=stage_payment.id,
            user_id=None,
            provider=PaymentProvider.SSLCOMMERZ,
            currency=currency,
            amount=amount,
            idempotency_key=idempotency_key,
            merchant_ref=merchant_ref,
        )
        payment.redirect_url = gateway_result.redirect_url
        payment.gateway_transaction_id = gateway_result.gateway_transaction_id
        payment.gateway_status = gateway_result.gateway_status

        saved = await self.payment_repo.create(payment)

        token.last_accessed_at = now
        await self.rd_service_repo.update_tracking_token(token)

        return self._result(stage_payment, saved, False)

    @staticmethod
    def _result(stage_payment, payment, reused: bool):
        return InitiateGuestRDServicePaymentResult(
            payment_uuid=payment.uuid or "",
            stage_payment_uuid=str(stage_payment.uuid),
            payment_stage=stage_payment.payment_stage,
            amount=stage_payment.amount,
            currency=stage_payment.currency,
            redirect_url=payment.redirect_url,
            reused=reused,
        )
