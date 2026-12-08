from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.counseling.infrastructure.persistence.models import CounselingBookingModel, CounselingSlotModel
from app.modules.course_enrollment.infrastructure.persistence.models import CourseEnrollmentModel
from app.modules.course.infrastructure.persistence.models import CourseModel

from app.core.database import get_db
from app.modules.it_services.infrastructure.persistence.models import ITServiceRequestModel
from app.modules.consultancy.infrastructure.persistence.models import ConsultancyRequestModel
from app.modules.it_services.infrastructure.persistence.quotation_models import (
    ITServicePaymentModel,
    ITServiceQuotationModel,
)
from app.modules.rd_services.infrastructure.persistence.models import (
    RDServicePaymentModel,
    RDServiceQuotationModel,
    RDServiceRequestModel,
)

from app.core.auth import require_authenticated_user, require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.payment.api.dependencies import (
    get_initiate_payment_use_case,
    get_payment_repo,
    get_reconcile_use_case,
    get_refund_use_case,
)
from app.modules.payment.api.schemas import (
    InitiatePaymentRequest,
    InitiatePaymentResponse,
    PaymentListResponse,
    PaymentResponse,
    ReconcileResponse,
    RefundRequest,
    RefundResponse,
)
from app.modules.payment.domain.entities import PaymentStatus
from app.modules.payment.domain.exceptions import (
    PaymentAmountMismatchError,
    PaymentNotFoundError,
    PaymentNotPayableError,
    PaymentNotRefundableError,
    RefundExceedsPaymentError,
    UnknownPaymentProviderError,
)
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.payment.use_cases.initiate_payment import InitiatePaymentCommand, InitiatePaymentUseCase
from app.modules.payment.use_cases.reconcile_payments import ReconcilePaymentsUseCase
from app.modules.payment.use_cases.refund_payment import RefundPaymentCommand, RefundPaymentUseCase
from app.modules.user.domain.entities import User

router = APIRouter(prefix="/payments", tags=["payments"], route_class=CleanRoute)

DOMAIN_TO_APP = {
    PaymentNotFoundError: ("PAYMENT_NOT_FOUND", 404),
    PaymentAmountMismatchError: ("PAYMENT_AMOUNT_MISMATCH", 409),
    PaymentNotRefundableError: ("PAYMENT_NOT_REFUNDABLE", 409),
    RefundExceedsPaymentError: ("REFUND_EXCEEDS_PAYMENT", 422),
    UnknownPaymentProviderError: ("UNKNOWN_PAYMENT_PROVIDER", 422),
    PaymentNotPayableError: ("PAYMENT_NOT_PAYABLE", 409),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


@router.post(
    "",
    response_model=SuccessEnvelope[InitiatePaymentResponse],
    status_code=201,
    responses={
        404: {"model": ErrorEnvelope, "description": "Enrollment not found"},
        422: {"model": ErrorEnvelope, "description": "Unknown provider"},
    },
    summary="Start a payment",
)
async def initiate_payment(
    request: InitiatePaymentRequest,
    current_user: User = Depends(require_permission("payment:create")),
    use_case: InitiatePaymentUseCase = Depends(get_initiate_payment_use_case),
):
    """Open a payment and return where to send the customer.

    Repeating an identical request returns the payment already open rather than
    charging twice.
    """
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            InitiatePaymentCommand(
                enrollment_uuid=request.enrollment_uuid,
                counseling_booking_uuid=request.counseling_booking_uuid,
                consultancy_request_uuid=request.consultancy_request_uuid,
                user_id=current_user.id,
                provider=request.provider,
                idempotency_key=request.idempotency_key,
            )
        )
    except (
    PaymentNotFoundError,
    PaymentNotPayableError,
    UnknownPaymentProviderError,
    ) as e:
        raise _map_error(e) from e

    return SuccessEnvelope(
        statusCode=201,
        data=InitiatePaymentResponse(
            payment_uuid=result.payment.uuid or "", redirect_url=result.redirect_url, reused=result.reused
        ),
    )


@router.get("/me", response_model=SuccessEnvelope[PaymentListResponse], summary="List my payments")
async def list_my_payments(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_authenticated_user),
    repo: IPaymentRepository = Depends(get_payment_repo),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    payments, total = await repo.list_all(
        user_id=current_user.id, pagination=PaginationParams(offset=offset, limit=limit)
    )
    response_items = await _enrich_payment_responses(payments, db)
    return SuccessEnvelope(
        statusCode=200,
        data=PaymentListResponse(
            items=response_items, total=total, offset=offset, limit=limit
        ),
    )

async def _enrich_payment_responses(payments, db: AsyncSession):
    """Attach target-specific details without changing payment domain entities."""
    items = [PaymentResponse.from_entity(payment) for payment in payments]
    metadata = {}

    enrollment_ids = [
        payment.enrollment_id for payment in payments
        if getattr(payment, "enrollment_id", None) is not None
    ]
    if enrollment_ids:
        rows = await db.execute(
            select(CourseEnrollmentModel, CourseModel, UserModel)
            .join(CourseModel, CourseModel.id == CourseEnrollmentModel.course_id)
            .join(UserModel, UserModel.id == CourseEnrollmentModel.student_id)
            .where(CourseEnrollmentModel.id.in_(enrollment_ids))
        )
        for enrollment, course, student in rows.unique().all():
            student_name = " ".join(
                part for part in (student.first_name, student.last_name) if part
            ) or student.username
            metadata[("course", enrollment.id)] = {
                "course_enrollment_uuid": str(enrollment.uuid),
                "course_name": course.name,
                "course_slug": course.slug,
                "course_student_name": student_name,
                "course_student_email": student.email,
                "course_enrollment_status": enrollment.enrollment_status,
                "course_payment_status": enrollment.payment_status,
            }

    booking_ids = [
        payment.counseling_booking_id for payment in payments
        if getattr(payment, "counseling_booking_id", None) is not None
    ]
    if booking_ids:
        rows = await db.execute(
            select(CounselingBookingModel, CounselingSlotModel, UserModel)
            .join(CounselingSlotModel, CounselingSlotModel.id == CounselingBookingModel.slot_id)
            .join(UserModel, UserModel.id == CounselingBookingModel.student_id)
            .where(CounselingBookingModel.id.in_(booking_ids))
        )
        for booking, slot, student in rows.unique().all():
            student_name = " ".join(
                part for part in (student.first_name, student.last_name) if part
            ) or student.username
            metadata[("counseling", booking.id)] = {
                "counseling_booking_uuid": str(booking.uuid),
                "counseling_student_name": student_name,
                "counseling_student_email": student.email,
                "counseling_package_name": slot.package_name,
                "counseling_slot_start": slot.start_time,
                "counseling_slot_end": slot.end_time,
                "counseling_duration_minutes": slot.duration_minutes,
                "counseling_session_mode": slot.session_mode,
                "counseling_booking_status": booking.status,
                "counseling_booking_payment_status": booking.payment_status,
                "counseling_payment_flow": booking.payment_flow,
            }

    consultancy_ids = [
        payment.consultancy_request_id for payment in payments
        if getattr(payment, "consultancy_request_id", None) is not None
    ]
    if consultancy_ids:
        rows = await db.execute(
            select(ConsultancyRequestModel, UserModel)
            .join(UserModel, UserModel.id == ConsultancyRequestModel.student_id)
            .where(ConsultancyRequestModel.id.in_(consultancy_ids))
        )
        for request, student in rows.unique().all():
            student_name = " ".join(
                part for part in (student.first_name, student.last_name) if part
            ) or student.username
            metadata[("consultancy", request.id)] = {
                "consultancy_request_uuid": str(request.uuid),
                "consultancy_subject": request.subject,
                "consultancy_student_name": student_name,
                "consultancy_student_email": student.email,
                "consultancy_payment_type": request.payment_type,
                "consultancy_approved_amount": request.approved_amount,
                "consultancy_payment_status": request.payment_status,
                "consultancy_request_status": request.status,
            }

    it_service_ids = [
        payment.it_service_payment_id for payment in payments
        if getattr(payment, "it_service_payment_id", None) is not None
    ]
    if it_service_ids:
        rows = await db.execute(
            select(ITServicePaymentModel, ITServiceQuotationModel, ITServiceRequestModel)
            .join(
                ITServiceQuotationModel,
                ITServiceQuotationModel.id == ITServicePaymentModel.quotation_id,
            )
            .join(
                ITServiceRequestModel,
                ITServiceRequestModel.id == ITServiceQuotationModel.request_id,
            )
            .where(ITServicePaymentModel.id.in_(it_service_ids))
        )
        for stage_payment, quotation, request in rows.unique().all():
            metadata[("it_service", stage_payment.id)] = {
                "it_service_payment_stage": stage_payment.payment_stage,
                "it_service_request_uuid": str(request.uuid),
                "it_service_customer_name": request.name,
                "it_service_customer_email": request.email,
                "it_service_project_title": request.project_title,
                "it_service_service_slug": request.service_slug,
            }

    rd_service_ids = [
        payment.rd_service_payment_id for payment in payments
        if getattr(payment, "rd_service_payment_id", None) is not None
    ]
    if rd_service_ids:
        rows = await db.execute(
            select(RDServicePaymentModel, RDServiceQuotationModel, RDServiceRequestModel)
            .join(
                RDServiceQuotationModel,
                RDServiceQuotationModel.id == RDServicePaymentModel.quotation_id,
            )
            .join(
                RDServiceRequestModel,
                RDServiceRequestModel.id == RDServiceQuotationModel.request_id,
            )
            .where(RDServicePaymentModel.id.in_(rd_service_ids))
        )
        for stage_payment, quotation, request in rows.unique().all():
            metadata[("rd_service", stage_payment.id)] = {
                "rd_service_payment_stage": stage_payment.payment_stage,
                "rd_service_request_uuid": str(request.uuid),
                "rd_service_customer_name": request.name,
                "rd_service_customer_email": request.email,
                "rd_service_project_title": request.project_title,
                "rd_service_service_slug": request.service_slug,
            }

    enriched = []
    for payment, item in zip(payments, items):
        if getattr(payment, "enrollment_id", None) is not None:
            details = metadata.get(("course", payment.enrollment_id))
        elif getattr(payment, "counseling_booking_id", None) is not None:
            details = metadata.get(("counseling", payment.counseling_booking_id))
        elif getattr(payment, "consultancy_request_id", None) is not None:
            details = metadata.get(("consultancy", payment.consultancy_request_id))
        elif getattr(payment, "it_service_payment_id", None) is not None:
            details = metadata.get(("it_service", payment.it_service_payment_id))
        elif getattr(payment, "rd_service_payment_id", None) is not None:
            details = metadata.get(("rd_service", payment.rd_service_payment_id))
        else:
            details = None
        enriched.append(item.model_copy(update=details) if details else item)
    return enriched


@router.get(
    "",
    dependencies=[Depends(require_permission("payment:list"))],
    response_model=SuccessEnvelope[PaymentListResponse],
    summary="List payments (admin)",
)
async def list_payments(
    user_id: int | None = Query(default=None),
    status: PaymentStatus | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    repo: IPaymentRepository = Depends(get_payment_repo),
    db: AsyncSession = Depends(get_db),
):
    payments, total = await repo.list_all(
        user_id=user_id, status=status, pagination=PaginationParams(offset=offset, limit=limit)
    )

    response_items = await _enrich_payment_responses(payments, db)

    return SuccessEnvelope(
        statusCode=200,
        data=PaymentListResponse(
            items=response_items, total=total, offset=offset, limit=limit
        ),
    )


@router.get(
    "/{uuid}",
    dependencies=[Depends(require_permission("payment:read"))],
    response_model=SuccessEnvelope[PaymentResponse],
    responses={404: {"model": ErrorEnvelope, "description": "Payment not found"}},
    summary="Get a payment (admin)",
)
async def get_payment(
    uuid: str,
    repo: IPaymentRepository = Depends(get_payment_repo),
    db: AsyncSession = Depends(get_db),
):
    payment = await repo.get_by_uuid(uuid)
    if payment is None:
        raise _map_error(PaymentNotFoundError(f"Payment '{uuid}' not found."))
    enriched = await _enrich_payment_responses([payment], db)
    return SuccessEnvelope(statusCode=200, data=enriched[0])


@router.post(
    "/{uuid}/refunds",
    response_model=SuccessEnvelope[RefundResponse],
    status_code=201,
    responses={
        404: {"model": ErrorEnvelope, "description": "Payment not found"},
        409: {"model": ErrorEnvelope, "description": "Payment cannot be refunded"},
        422: {"model": ErrorEnvelope, "description": "Refund exceeds the payment"},
    },
    summary="Refund a payment",
)
async def refund_payment(
    uuid: str,
    request: RefundRequest,
    current_user: User = Depends(require_permission("payment:refund")),
    use_case: RefundPaymentUseCase = Depends(get_refund_use_case),
):
    """Return money. A full refund also cancels the enrollment it bought."""
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            RefundPaymentCommand(
                payment_uuid=uuid, amount=request.amount, requested_by=current_user.id, reason=request.reason
            )
        )
    except (PaymentNotFoundError, PaymentNotRefundableError, RefundExceedsPaymentError) as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=201, data=RefundResponse.from_entities(result.refund, result.payment))


