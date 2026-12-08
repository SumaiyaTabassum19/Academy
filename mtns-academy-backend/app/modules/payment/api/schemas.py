from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.pagination import PaginatedResponse
from app.modules.payment.domain.entities import Payment, PaymentProvider, PaymentStatus, Refund


# class InitiatePaymentRequest(BaseModel):
    # enrollment_uuid: str = Field(description="The enrollment being paid for.")
    # provider: PaymentProvider = Field(default=PaymentProvider.SSLCOMMERZ, description="Gateway to charge through.")
class InitiatePaymentRequest(BaseModel):
    enrollment_uuid: str | None = Field(default=None, description="Course enrollment UUID.")
    counseling_booking_uuid: str | None = Field(default=None, description="Counselling booking UUID.")
    consultancy_request_uuid: str | None = Field(default=None, description="Approved Consultancy request UUID.")
    provider: PaymentProvider = Field(
        default=PaymentProvider.SSLCOMMERZ,
        description="Gateway to charge through.",
    )
    idempotency_key: str | None = Field(
        default=None,
        min_length=16,
        max_length=64,
    )

    @model_validator(mode="after")
    def validate_payment_target(self):
        targets = (
            bool(self.enrollment_uuid),
            bool(self.counseling_booking_uuid),
            bool(self.consultancy_request_uuid),
        )
        if sum(targets) != 1:
            raise ValueError("Provide exactly one payment target: enrollment, counseling booking, or Consultancy request.")
        return self


class InitiatePaymentResponse(BaseModel):
    payment_uuid: str
    redirect_url: str = Field(description="Send the customer here to complete payment.")
    reused: bool = Field(default=False, description="True when an identical request was already open.")


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    provider: str
    currency: str
    amount: Decimal
    status: str
    merchant_ref: str
    gateway_transaction_id: str | None
    gateway_status: str | None
    paid_at: datetime | None
    failure_code: str | None
    failure_reason: str | None
    created_at: datetime | None
    payment_target: str = "course"
    it_service_payment_stage: str | None = None
    it_service_request_uuid: str | None = None
    it_service_customer_name: str | None = None
    it_service_customer_email: str | None = None
    it_service_project_title: str | None = None
    it_service_service_slug: str | None = None

    course_enrollment_uuid: str | None = None
    course_name: str | None = None
    course_slug: str | None = None
    course_student_name: str | None = None
    course_student_email: str | None = None
    course_enrollment_status: str | None = None
    course_payment_status: str | None = None

    counseling_booking_uuid: str | None = None
    counseling_student_name: str | None = None
    counseling_student_email: str | None = None
    counseling_package_name: str | None = None
    counseling_slot_start: datetime | None = None
    counseling_slot_end: datetime | None = None
    counseling_duration_minutes: int | None = None
    counseling_session_mode: str | None = None
    counseling_booking_status: str | None = None
    counseling_booking_payment_status: str | None = None
    counseling_payment_flow: str | None = None

    consultancy_request_uuid: str | None = None
    consultancy_subject: str | None = None
    consultancy_student_name: str | None = None
    consultancy_student_email: str | None = None
    consultancy_payment_type: str | None = None
    consultancy_approved_amount: Decimal | None = None
    consultancy_payment_status: str | None = None
    consultancy_request_status: str | None = None

    rd_service_payment_stage: str | None = None
    rd_service_request_uuid: str | None = None
    rd_service_customer_name: str | None = None
    rd_service_customer_email: str | None = None
    rd_service_project_title: str | None = None
    rd_service_service_slug: str | None = None

    @classmethod
    def from_entity(cls, payment: Payment) -> PaymentResponse:
        return cls(
            uuid=payment.uuid or "",
            provider=payment.provider.value,
            currency=payment.currency.value,
            amount=payment.amount,
            status=payment.status.value,
            merchant_ref=payment.merchant_ref,
            gateway_transaction_id=payment.gateway_transaction_id,
            gateway_status=payment.gateway_status,
            paid_at=payment.paid_at,
            failure_code=payment.failure_code,
            failure_reason=payment.failure_reason,
            created_at=payment.created_at,
            payment_target=(
                "it_service" if getattr(payment, "it_service_payment_id", None)
                else "rd_service" if getattr(payment, "rd_service_payment_id", None)
                else "consultancy" if getattr(payment, "consultancy_request_id", None)
                else "counseling" if getattr(payment, "counseling_booking_id", None)
                else "course"
            ),
        )



class FreeServiceResponse(BaseModel):
    service_type: str
    uuid: str
    service_slug: str
    project_title: str | None = None
    status: str
    total_amount: Decimal
    currency: str
    created_at: datetime | None = None


class PaymentListResponse(PaginatedResponse[PaymentResponse]):
    free_services: list[FreeServiceResponse] = Field(default_factory=list)



class RefundRequest(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2, description="How much to return.")
    reason: str = Field(default="", max_length=500, description="Why, for the audit trail.")


class RefundResponse(BaseModel):
    uuid: str
    amount: Decimal
    status: str
    gateway_refund_id: str | None
    payment_status: str

    @classmethod
    def from_entities(cls, refund: Refund, payment: Payment) -> RefundResponse:
        return cls(
            uuid=refund.uuid or "",
            amount=refund.amount,
            status=refund.status.value,
            gateway_refund_id=refund.gateway_refund_id,
            payment_status=payment.status.value,
        )


class ReconcileResponse(BaseModel):
    examined: int
    settled: int
    still_unsettled: int


class WebhookAckResponse(BaseModel):
    """Gateways treat any non-2xx as a delivery failure and retry.

    A duplicate or unmatched event is acknowledged rather than errored, so the
    gateway stops retrying something we have deliberately ignored.
    """

    received: bool = True
    already_processed: bool = False


__all__ = [
    "InitiatePaymentRequest",
    "InitiatePaymentResponse",
    "PaymentListResponse",
    "PaymentResponse",
    "PaymentStatus",
    "ReconcileResponse",
    "RefundRequest",
    "RefundResponse",
    "WebhookAckResponse",
]
