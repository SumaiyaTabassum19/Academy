from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.modules.course.infrastructure.persistence.repository import (
    SQLAlchemyCoursePriceRepository,
    SQLAlchemyPublicCourseRepository,
)
from app.modules.guest_course_order.infrastructure.persistence.models import (
    GuestCourseOrderModel,
)
from app.modules.guest_course_order.infrastructure.persistence.repository import (
    SQLAlchemyGuestCourseOrderRepository,
)


@dataclass(frozen=True, slots=True)
class CreateGuestCourseOrderCommand:
    course_slug: str
    guest_name: str
    guest_email: str
    guest_phone: str
    idempotency_key: str


class CreateGuestCourseOrderUseCase:
    """Create a price-locked order for a published course guest checkout."""

    def __init__(
        self,
        order_repo: SQLAlchemyGuestCourseOrderRepository,
        course_repo: SQLAlchemyPublicCourseRepository,
        course_price_repo: SQLAlchemyCoursePriceRepository,
    ) -> None:
        self.order_repo = order_repo
        self.course_repo = course_repo
        self.course_price_repo = course_price_repo

    async def execute(
        self, command: CreateGuestCourseOrderCommand
    ) -> GuestCourseOrderModel:
        slug = command.course_slug.strip()
        name = command.guest_name.strip()
        email = command.guest_email.strip().lower()
        phone = command.guest_phone.strip()
        key = command.idempotency_key.strip()

        if not all((slug, name, email, phone, key)):
            raise ValueError("Course and guest information are required.")
        if len(key) > 128:
            raise ValueError("Idempotency key must not exceed 128 characters.")

        existing = await self.order_repo.get_by_idempotency_key(key)
        if existing is not None:
            if (
                existing.course_slug != slug
                or existing.guest_email.lower() != email
                or existing.guest_phone != phone
            ):
                raise ValueError("This idempotency key has already been used.")
            if existing.status not in {"pending", "claim_pending"}:
                raise ValueError("This checkout order is no longer payable.")
            if existing.expires_at <= datetime.now(UTC) and existing.status == "pending":
                raise ValueError("This checkout order has expired.")
            return existing

        course = await self.course_repo.get_published_by_slug(slug)
        if course is None:
            raise ValueError("Published course was not found.")

        price = await self.course_price_repo.get_active_for_course(course.id)
        if price is None:
            raise ValueError("This course does not have an active price.")

        breakdown = price.breakdown()
        total = Decimal(str(breakdown.total_amount))
        if total <= Decimal("0"):
            raise ValueError(
                "Free courses must use the free enrollment flow, not paid checkout."
            )

        currency_value = breakdown.currency
        currency = (
            currency_value.value
            if hasattr(currency_value, "value")
            else str(currency_value)
        )
        course_uuid = getattr(course, "uuid", None)

        order = GuestCourseOrderModel(
            course_id=course.id,
            course_uuid=course_uuid,
            course_slug=course.slug,
            course_name=course.name,
            guest_name=name,
            guest_email=email,
            guest_phone=phone,
            currency=currency,
            unit_price=Decimal(str(breakdown.unit_price)),
            discount_amount=Decimal(str(breakdown.discount_amount)),
            vat_amount=Decimal(str(breakdown.vat_amount)),
            tax_amount=Decimal(str(breakdown.tax_amount)),
            service_charge_amount=Decimal(str(breakdown.service_charge_amount)),
            total_amount=total,
            status="pending",
            idempotency_key=key,
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
        return await self.order_repo.create(order)
