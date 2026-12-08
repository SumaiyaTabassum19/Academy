from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.event_bus import IEventBus
from app.core.settings import settings
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.course_enrollment.infrastructure.persistence.repository import SQLAlchemyCourseEnrollmentRepository
from app.modules.counseling.infrastructure.persistence.repository import SQLAlchemyCounselingBookingRepository, SQLAlchemyCounselingSlotRepository
from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.domain.gateway import IPaymentGateway
from app.modules.payment.domain.interfaces import IPaymentEventRepository, IPaymentRepository, IRefundRepository
from app.modules.payment.infrastructure.gateways.registry import get_gateway
from app.modules.payment.infrastructure.persistence.repository import (
    SQLAlchemyPaymentEventRepository,
    SQLAlchemyPaymentRepository,
    SQLAlchemyRefundRepository,
)
from app.modules.payment.use_cases.confirm_payment import ConfirmPaymentUseCase
from app.modules.payment.use_cases.initiate_payment import InitiatePaymentUseCase
from app.modules.payment.use_cases.reconcile_payments import ReconcilePaymentsUseCase
from app.modules.payment.use_cases.refund_payment import RefundPaymentUseCase
from app.modules.it_services.infrastructure.persistence.payment_repository import SQLAlchemyITServicePaymentRepository
from app.modules.rd_services.infrastructure.persistence.payment_repository import SQLAlchemyRDServicePaymentRepository
from app.modules.user.domain.interfaces import IUserRepository
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository


def get_event_bus(request: Request) -> IEventBus:
    return request.app.state.event_bus


async def get_payment_repo(db: AsyncSession = Depends(get_db)) -> IPaymentRepository:
    return SQLAlchemyPaymentRepository(db)


async def get_payment_event_repo(db: AsyncSession = Depends(get_db)) -> IPaymentEventRepository:
    return SQLAlchemyPaymentEventRepository(db)


async def get_refund_repo(db: AsyncSession = Depends(get_db)) -> IRefundRepository:
    return SQLAlchemyRefundRepository(db)


async def get_enrollment_repo(db: AsyncSession = Depends(get_db)) -> ICourseEnrollmentRepository:
    return SQLAlchemyCourseEnrollmentRepository(db)


async def get_counseling_booking_repo(db: AsyncSession = Depends(get_db)):
    return SQLAlchemyCounselingBookingRepository(db)


async def get_counseling_slot_repo(db: AsyncSession = Depends(get_db)):
    return SQLAlchemyCounselingSlotRepository(db)




async def get_it_service_payment_repo(db: AsyncSession = Depends(get_db)):
    return SQLAlchemyITServicePaymentRepository(db)


async def get_rd_service_payment_repo(db: AsyncSession = Depends(get_db)):
    return SQLAlchemyRDServicePaymentRepository(db)

async def get_user_repo(db: AsyncSession = Depends(get_db)) -> IUserRepository:
    return SQLAlchemyUserRepository(db)


def default_gateway() -> IPaymentGateway:
    return get_gateway(PaymentProvider(settings.PAYMENT_DEFAULT_PROVIDER))


async def get_initiate_payment_use_case(
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    user_repo: IUserRepository = Depends(get_user_repo),
    event_bus: IEventBus = Depends(get_event_bus),
    counseling_booking_repo=Depends(get_counseling_booking_repo),
    counseling_slot_repo=Depends(get_counseling_slot_repo),
) -> InitiatePaymentUseCase:
    return InitiatePaymentUseCase(
        payment_repo=payment_repo,
        enrollment_repo=enrollment_repo,
        user_repo=user_repo,
        gateway=default_gateway(),
        event_bus=event_bus,
        counseling_booking_repo=counseling_booking_repo,
        counseling_slot_repo=counseling_slot_repo,
    )


def build_confirm_use_case(
    payment_repo: IPaymentRepository,
    event_repo: IPaymentEventRepository,
    enrollment_repo: ICourseEnrollmentRepository,
    event_bus: IEventBus,
    provider: PaymentProvider,
    counseling_booking_repo=None,
    it_service_repo=None,
    rd_service_repo=None,
) -> ConfirmPaymentUseCase:
    return ConfirmPaymentUseCase(
        payment_repo=payment_repo,
        event_repo=event_repo,
        enrollment_repo=enrollment_repo,
        gateway=get_gateway(provider),
        event_bus=event_bus,
        counseling_booking_repo=counseling_booking_repo,
        it_service_repo=it_service_repo,
        rd_service_repo=rd_service_repo,
    )


async def get_refund_use_case(
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    refund_repo: IRefundRepository = Depends(get_refund_repo),
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    event_bus: IEventBus = Depends(get_event_bus),
    counseling_booking_repo=Depends(get_counseling_booking_repo),
    it_service_repo=Depends(get_it_service_payment_repo),
    rd_service_repo=Depends(get_rd_service_payment_repo),
) -> RefundPaymentUseCase:
    return RefundPaymentUseCase(
        payment_repo=payment_repo,
        refund_repo=refund_repo,
        enrollment_repo=enrollment_repo,
        gateway=default_gateway(),
        event_bus=event_bus,
        counseling_booking_repo=counseling_booking_repo,
        it_service_repo=it_service_repo,
        rd_service_repo=rd_service_repo,
    )


async def get_reconcile_use_case(
    payment_repo: IPaymentRepository = Depends(get_payment_repo),
    event_repo: IPaymentEventRepository = Depends(get_payment_event_repo),
    enrollment_repo: ICourseEnrollmentRepository = Depends(get_enrollment_repo),
    event_bus: IEventBus = Depends(get_event_bus),
    counseling_booking_repo=Depends(get_counseling_booking_repo),
    it_service_repo=Depends(get_it_service_payment_repo),
    rd_service_repo=Depends(get_rd_service_payment_repo),
) -> ReconcilePaymentsUseCase:
    return ReconcilePaymentsUseCase(
        payment_repo=payment_repo,
        confirm=build_confirm_use_case(
            payment_repo, event_repo, enrollment_repo, event_bus, PaymentProvider(settings.PAYMENT_DEFAULT_PROVIDER), counseling_booking_repo, it_service_repo, rd_service_repo
        ),
    )



from app.modules.it_services.use_cases.initiate_guest_payment import (
    InitiateGuestITServicePaymentUseCase,
)


async def get_initiate_guest_it_service_payment_use_case(
    it_service_repo=Depends(get_it_service_payment_repo),
    payment_repo=Depends(get_payment_repo),
):
    gateway = get_gateway(PaymentProvider.SSLCOMMERZ)
    return InitiateGuestITServicePaymentUseCase(
        it_service_repo=it_service_repo,
        payment_repo=payment_repo,
        gateway=gateway,
    )

from app.modules.rd_services.use_cases.initiate_guest_payment import (
    InitiateGuestRDServicePaymentUseCase,
)


async def get_initiate_guest_rd_service_payment_use_case(
    rd_service_repo=Depends(get_rd_service_payment_repo),
    payment_repo=Depends(get_payment_repo),
):
    gateway = get_gateway(PaymentProvider.SSLCOMMERZ)
    return InitiateGuestRDServicePaymentUseCase(
        rd_service_repo=rd_service_repo,
        payment_repo=payment_repo,
        gateway=gateway,
    )






from app.modules.guest_course_order.infrastructure.persistence.repository import (
    SQLAlchemyGuestCourseOrderRepository,
)


async def get_guest_course_order_repo(db: AsyncSession = Depends(get_db)):
    return SQLAlchemyGuestCourseOrderRepository(db)
