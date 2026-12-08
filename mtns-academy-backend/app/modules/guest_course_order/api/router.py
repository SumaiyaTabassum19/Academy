from datetime import UTC, datetime
from uuid import UUID
from decimal import Decimal

from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.core.exceptions import AppException
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.auth.api.dependencies import get_rbac_repo, require_authenticated_user
from app.modules.course_enrollment.infrastructure.persistence.models import CourseEnrollmentModel
from app.modules.payment.infrastructure.persistence.models import PaymentModel
from app.modules.guest_course_order.infrastructure.persistence.models import GuestCourseOrderModel
from app.modules.user.domain.entities import User, UserStatus
from app.modules.course.infrastructure.persistence.repository import (
    SQLAlchemyCoursePriceRepository,
    SQLAlchemyPublicCourseRepository,
)
from app.modules.guest_course_order.infrastructure.persistence.repository import (
    SQLAlchemyGuestCourseOrderRepository,
)
from app.modules.guest_course_order.use_cases.create_order import (
    CreateGuestCourseOrderCommand,
    CreateGuestCourseOrderUseCase,
)
from app.modules.guest_course_order.use_cases.initiate_guest_payment import (
    InitiateGuestCoursePaymentCommand,
    InitiateGuestCoursePaymentUseCase,
)
from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.infrastructure.gateways.registry import get_gateway
from app.modules.payment.domain.interfaces import IPaymentRepository

from app.modules.payment.infrastructure.persistence.repository import (
    SQLAlchemyPaymentRepository,
)
from sqlalchemy.ext.asyncio import AsyncSession


router = APIRouter(
    prefix="/public/guest-course-orders",
    tags=["guest-course-checkout"],
    route_class=CleanRoute,
)


class GuestCourseOrderCreateRequest(BaseModel):
    course_slug: str = Field(min_length=1, max_length=300)
    guest_name: str = Field(min_length=2, max_length=255)
    guest_email: str = Field(min_length=5, max_length=320)
    guest_phone: str = Field(min_length=7, max_length=32)


class GuestCourseOrderResponse(BaseModel):
    order_uuid: str
    course_name: str
    course_slug: str
    amount: Decimal
    currency: str
    status: str
    expires_at: datetime


class GuestCourseCheckoutResponse(BaseModel):
    order_uuid: str
    payment_uuid: str
    course_name: str
    amount: Decimal
    currency: str
    redirect_url: str
    reused: bool



class GuestCourseOrderClaimResponse(BaseModel):
    order_uuid: str
    enrollment_uuid: str
    course_name: str
    enrollment_status: str
    payment_status: str
    already_claimed: bool = False


@router.post(
    "/{order_uuid}/claim",
    response_model=SuccessEnvelope[GuestCourseOrderClaimResponse],
    dependencies=[Depends(rate_limit(10, 60, scope="guest_course_claim"))],
    summary="Claim a verified guest course payment into a student account",
)
async def claim_guest_course_order(
    order_uuid: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    rbac_repo=Depends(get_rbac_repo),
):
    # Activation/login proves account ownership; still enforce ACTIVE here.
    if (
        current_user.id is None
        or current_user.deleted_at is not None
        or current_user.status != UserStatus.ACTIVE
    ):
        raise AppException(
            code="ACTIVE_ACCOUNT_REQUIRED",
            status_code=403,
            detail="An active, email-verified account is required to claim this order.",
        )

    if not await rbac_repo.user_has_role(current_user.id, "student"):
        raise AppException(
            code="STUDENT_ROLE_REQUIRED",
            status_code=403,
            detail="A student account is required to claim a course order.",
        )

    try:
        parsed_uuid = UUID(order_uuid)
    except (ValueError, TypeError, AttributeError) as exc:
        raise AppException(
            code="GUEST_ORDER_NOT_FOUND",
            status_code=404,
            detail="Guest course order was not found.",
        ) from exc

    # Lock the order so two concurrent claim requests cannot both enroll.
    order = await db.scalar(
        select(GuestCourseOrderModel)
        .where(GuestCourseOrderModel.uuid == parsed_uuid)
        .with_for_update()
    )

    if order is None:
        raise AppException(
            code="GUEST_ORDER_NOT_FOUND",
            status_code=404,
            detail="Guest course order was not found.",
        )

    user_email = current_user.email.value.strip().lower()
    order_email = order.guest_email.strip().lower()

    if user_email != order_email:
        raise AppException(
            code="GUEST_ORDER_EMAIL_MISMATCH",
            status_code=403,
            detail="Sign in with the email address used for this guest payment.",
        )

    # An idempotent retry by the same account returns the existing enrollment.
    if order.status == "claimed":
        if order.claimed_user_id != current_user.id:
            raise AppException(
                code="GUEST_ORDER_ALREADY_CLAIMED",
                status_code=409,
                detail="This guest course order has already been claimed.",
            )

        existing = await db.scalar(
            select(CourseEnrollmentModel).where(
                CourseEnrollmentModel.course_id == order.course_id,
                CourseEnrollmentModel.student_id == current_user.id,
            )
        )
        if existing is None:
            raise AppException(
                code="GUEST_ORDER_ENROLLMENT_MISSING",
                status_code=409,
                detail="The claimed order has no associated enrollment. Please contact support.",
            )

        claimed_payment = await db.scalar(
            select(PaymentModel)
            .where(
                PaymentModel.guest_course_order_id == order.id,
                PaymentModel.status == "succeeded",
                PaymentModel.amount == order.total_amount,
                PaymentModel.currency == order.currency,
                PaymentModel.paid_at.is_not(None),
            )
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
        if claimed_payment is not None:
            if claimed_payment.user_id not in (None, current_user.id):
                raise AppException(
                    code="GUEST_ORDER_PAYMENT_USER_MISMATCH",
                    status_code=409,
                    detail="The payment is linked to another account. Please contact support.",
                )
            claimed_payment.user_id = current_user.id
            await db.flush()

        return SuccessEnvelope(
            statusCode=200,
            data=GuestCourseOrderClaimResponse(
                order_uuid=str(order.uuid),
                enrollment_uuid=str(existing.uuid),
                course_name=order.course_name,
                enrollment_status=existing.enrollment_status,
                payment_status=existing.payment_status,
                already_claimed=True,
            ),
        )

    if order.status != "claim_pending" or order.paid_at is None:
        raise AppException(
            code="GUEST_ORDER_NOT_PAID",
            status_code=409,
            detail="This order is not ready to be claimed. Complete verified payment first.",
        )

    # Defense in depth: require a server-verified successful payment
    # matching this exact guest order's amount and currency.
    verified_payment = await db.scalar(
        select(PaymentModel)
        .where(
            PaymentModel.guest_course_order_id == order.id,
            PaymentModel.status == "succeeded",
            PaymentModel.amount == order.total_amount,
            PaymentModel.currency == order.currency,
            PaymentModel.paid_at.is_not(None),
        )
        .order_by(PaymentModel.created_at.desc())
        .limit(1)
    )

    if verified_payment is None:
        raise AppException(
            code="GUEST_ORDER_PAYMENT_NOT_VERIFIED",
            status_code=409,
            detail="A matching verified successful payment could not be found for this order.",
        )

    if verified_payment.user_id not in (None, current_user.id):
        raise AppException(
            code="GUEST_ORDER_PAYMENT_USER_MISMATCH",
            status_code=409,
            detail="The payment is linked to another account. Please contact support.",
        )

    verified_payment.user_id = current_user.id

    # Never silently merge a newly paid order into an older enrollment.
    existing = await db.scalar(
        select(CourseEnrollmentModel).where(
            CourseEnrollmentModel.course_id == order.course_id,
            CourseEnrollmentModel.student_id == current_user.id,
        )
    )
    if existing is not None:
        raise AppException(
            code="COURSE_ENROLLMENT_ALREADY_EXISTS",
            status_code=409,
            detail="This account already has an enrollment for this course. Contact support to resolve the guest payment.",
        )

    enrollment = CourseEnrollmentModel(
        course_id=order.course_id,
        student_id=current_user.id,
        enrollment_status="active",
        payment_status="paid",
        payment_type="paid",
        price_id=None,
        currency=order.currency,
        unit_price=order.unit_price,
        discount_amount=order.discount_amount,
        vat_amount=order.vat_amount,
        tax_amount=order.tax_amount,
        service_charge_amount=order.service_charge_amount,
        total_amount=order.total_amount,
    )
    db.add(enrollment)
    await db.flush()

    order.status = "claimed"
    order.claimed_user_id = current_user.id
    order.claimed_at = datetime.now(UTC)

    await db.flush()

    return SuccessEnvelope(
        statusCode=200,
        data=GuestCourseOrderClaimResponse(
            order_uuid=str(order.uuid),
            enrollment_uuid=str(enrollment.uuid),
            course_name=order.course_name,
            enrollment_status=enrollment.enrollment_status,
            payment_status=enrollment.payment_status,
            already_claimed=False,
        ),
    )


@router.post(
    "",
    response_model=SuccessEnvelope[GuestCourseOrderResponse],
    status_code=201,
    dependencies=[Depends(rate_limit(10, 60, scope="guest_course_order"))],
    summary="Create a guest course checkout order",
)
async def create_guest_course_order(
    payload: GuestCourseOrderCreateRequest,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=8,
        max_length=128,
    ),
    db: AsyncSession = Depends(get_db),
):
    email = payload.guest_email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise AppException(
            code="INVALID_GUEST_EMAIL",
            status_code=422,
            detail="Please provide a valid email address.",
        )

    order_repo = SQLAlchemyGuestCourseOrderRepository(db)
    use_case = CreateGuestCourseOrderUseCase(
        order_repo=order_repo,
        course_repo=SQLAlchemyPublicCourseRepository(db),
        course_price_repo=SQLAlchemyCoursePriceRepository(db),
    )

    try:
        order = await use_case.execute(
            CreateGuestCourseOrderCommand(
                course_slug=payload.course_slug,
                guest_name=payload.guest_name,
                guest_email=email,
                guest_phone=payload.guest_phone,
                idempotency_key=idempotency_key,
            )
        )
    except ValueError as exc:
        raise AppException(
            code="GUEST_COURSE_ORDER_INVALID",
            status_code=422,
            detail=str(exc),
        ) from exc

    return SuccessEnvelope(
        statusCode=201,
        data=GuestCourseOrderResponse(
            order_uuid=str(order.uuid),
            course_name=order.course_name,
            course_slug=order.course_slug,
            amount=order.total_amount,
            currency=order.currency,
            status=order.status,
            expires_at=order.expires_at,
        ),
    )


@router.post(
    "/{order_uuid}/checkout",
    response_model=SuccessEnvelope[GuestCourseCheckoutResponse],
    dependencies=[Depends(rate_limit(10, 60, scope="guest_course_checkout"))],
    summary="Start payment checkout for a guest course order",
)
async def initiate_guest_course_checkout(
    order_uuid: str,
    db: AsyncSession = Depends(get_db),
):
    order_repo = SQLAlchemyGuestCourseOrderRepository(db)
    payment_repo: IPaymentRepository = SQLAlchemyPaymentRepository(db)

    use_case = InitiateGuestCoursePaymentUseCase(
        order_repo=order_repo,
        payment_repo=payment_repo,
        gateway=get_gateway(PaymentProvider.SSLCOMMERZ),
    )

    result = await use_case.execute(
        InitiateGuestCoursePaymentCommand(order_uuid=order_uuid)
    )

    return SuccessEnvelope(
        statusCode=200,
        data=GuestCourseCheckoutResponse(
            order_uuid=result.order_uuid,
            payment_uuid=result.payment_uuid,
            course_name=result.course_name,
            amount=result.amount,
            currency=result.currency,
            redirect_url=result.redirect_url,
            reused=result.reused,
        ),
    )

