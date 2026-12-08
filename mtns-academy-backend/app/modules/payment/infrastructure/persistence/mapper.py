import uuid as uuid_lib

from app.core.money import Currency
from app.modules.payment.domain.entities import (
    Payment,
    PaymentEvent,
    PaymentEventSource,
    PaymentProvider,
    PaymentStatus,
    Refund,
    RefundStatus,
)
from app.modules.payment.infrastructure.persistence.models import PaymentEventModel, PaymentModel, RefundModel


def map_payment_to_domain(orm: PaymentModel) -> Payment:
    return Payment(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        enrollment_id=orm.enrollment_id,
        counseling_booking_id=orm.counseling_booking_id,
        it_service_payment_id=orm.it_service_payment_id,
        rd_service_payment_id=orm.rd_service_payment_id,
        consultancy_request_id=orm.consultancy_request_id,
        guest_course_order_id=orm.guest_course_order_id,
        user_id=orm.user_id,
        provider=PaymentProvider(orm.provider),
        currency=Currency(orm.currency),
        amount=orm.amount,
        status=PaymentStatus(orm.status),
        idempotency_key=orm.idempotency_key,
        merchant_ref=orm.merchant_ref,
        gateway_transaction_id=orm.gateway_transaction_id,
        gateway_status=orm.gateway_status,
        redirect_url=orm.redirect_url,
        paid_at=orm.paid_at,
        failure_code=orm.failure_code,
        failure_reason=orm.failure_reason,
        raw_response=orm.raw_response,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
        deleted_at=orm.deleted_at,
    )


def map_payment_to_persistence(entity: Payment) -> PaymentModel:
    orm = PaymentModel(
        enrollment_id=entity.enrollment_id,
        counseling_booking_id=entity.counseling_booking_id,
        it_service_payment_id=entity.it_service_payment_id,
        rd_service_payment_id=entity.rd_service_payment_id,
        consultancy_request_id=entity.consultancy_request_id,
        guest_course_order_id=entity.guest_course_order_id,
        user_id=entity.user_id,
        provider=entity.provider.value,
        currency=entity.currency.value,
        amount=entity.amount,
        status=entity.status.value,
        idempotency_key=entity.idempotency_key,
        merchant_ref=entity.merchant_ref,
        gateway_transaction_id=entity.gateway_transaction_id,
        gateway_status=entity.gateway_status,
        redirect_url=entity.redirect_url,
        paid_at=entity.paid_at,
        failure_code=entity.failure_code,
        failure_reason=entity.failure_reason,
        raw_response=entity.raw_response,
    )
    if entity.id is not None:
        orm.id = entity.id
    if entity.uuid is not None:
        orm.uuid = uuid_lib.UUID(entity.uuid)
    return orm


def map_event_to_domain(orm: PaymentEventModel) -> PaymentEvent:
    return PaymentEvent(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        payment_id=orm.payment_id,
        source=PaymentEventSource(orm.source),
        provider=PaymentProvider(orm.provider),
        event_type=orm.event_type,
        signature_valid=orm.signature_valid,
        provider_event_id=orm.provider_event_id,
        payload=orm.payload or {},
        received_at=orm.received_at,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def map_event_to_persistence(entity: PaymentEvent) -> PaymentEventModel:
    orm = PaymentEventModel(
        payment_id=entity.payment_id,
        source=entity.source.value,
        provider=entity.provider.value,
        event_type=entity.event_type,
        signature_valid=entity.signature_valid,
        provider_event_id=entity.provider_event_id,
        payload=entity.payload,
    )
    if entity.id is not None:
        orm.id = entity.id
    return orm


def map_refund_to_domain(orm: RefundModel) -> Refund:
    return Refund(
        id=orm.id,
        uuid=str(orm.uuid) if orm.uuid else None,
        payment_id=orm.payment_id,
        amount=orm.amount,
        reason=orm.reason,
        status=RefundStatus(orm.status),
        gateway_refund_id=orm.gateway_refund_id,
        requested_by=orm.requested_by,
        approved_by=orm.approved_by,
        raw_response=orm.raw_response,
        created_at=orm.created_at,
        updated_at=orm.updated_at,
    )


def map_refund_to_persistence(entity: Refund) -> RefundModel:
    orm = RefundModel(
        payment_id=entity.payment_id,
        amount=entity.amount,
        reason=entity.reason,
        status=entity.status.value,
        gateway_refund_id=entity.gateway_refund_id,
        requested_by=entity.requested_by,
        approved_by=entity.approved_by,
        raw_response=entity.raw_response,
    )
    if entity.id is not None:
        orm.id = entity.id
    if entity.uuid is not None:
        orm.uuid = uuid_lib.UUID(entity.uuid)
    return orm
