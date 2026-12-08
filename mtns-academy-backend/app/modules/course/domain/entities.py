from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from app.core.money import Currency, Money, PriceBreakdown


class CourseStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


JsonDict = dict[str, object]


@dataclass
class Course:
    name: str
    slug: str
    id: int | None = None
    uuid: str | None = None
    description: str | None = None
    category_ids: list[int] = field(default_factory=list)
    category_names: list[str] = field(default_factory=list)
    instructor: int | None = None
    created_by: int | None = None
    teaching_assistant: int | None = None
    content: JsonDict | None = None
    duration: int | None = None
    demo_video_url: str | None = None
    published_at: datetime | None = None
    is_published: bool = False
    status: CourseStatus = CourseStatus.DRAFT
    instructor_revenue_share: Decimal = field(default_factory=lambda: Decimal("70.00"))
    meta: JsonDict | None = field(default=None)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def publish(self) -> None:
        self.status = CourseStatus.PUBLISHED
        self.is_published = True
        if not self.published_at:
            self.published_at = datetime.now(UTC)

    def archive(self) -> None:
        self.status = CourseStatus.ARCHIVED

    def revert_to_draft(self) -> None:
        self.status = CourseStatus.DRAFT
        self.is_published = False


@dataclass
class CoursePrice:
    """What a course costs, effective-dated.

    Prices are versioned rather than edited in place: once payments exist, an
    amount must stay reconcilable against what the student was actually quoted.
    Exactly one row per course is active at a time, enforced by a partial unique
    index.
    """

    course_id: int
    actual_price: Decimal
    id: int | None = None
    uuid: str | None = None
    currency: Currency = Currency.BDT
    discount_price: Decimal | None = None
    vat_percent: Decimal = field(default_factory=lambda: Decimal("0.00"))
    tax_percent: Decimal = field(default_factory=lambda: Decimal("0.00"))
    service_charge: Decimal = field(default_factory=lambda: Decimal("0.00"))
    is_active: bool = True
    effective_from: datetime | None = None
    effective_to: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    @property
    def payable_base(self) -> Money:
        """The discounted price when one is set, otherwise the list price."""
        base = self.discount_price if self.discount_price is not None else self.actual_price
        return Money(base, self.currency)

    def breakdown(self) -> PriceBreakdown:
        """Itemise what a student pays, for snapshotting onto an enrollment.

        VAT and tax are both charged on the discounted base, not on each other
        and not on the service charge.
        """
        base = self.payable_base
        vat = base.percent(self.vat_percent)
        tax = base.percent(self.tax_percent)
        service = Money(self.service_charge, self.currency)
        discount = Money(
            self.actual_price - base.amount if self.discount_price is not None else Decimal("0"), self.currency
        )
        total = base + vat + tax + service

        return PriceBreakdown(
            currency=self.currency,
            unit_price=self.actual_price,
            discount_amount=discount.amount,
            vat_amount=vat.amount,
            tax_amount=tax.amount,
            service_charge_amount=service.amount,
            total_amount=total.amount,
        )

    def deactivate(self, at: datetime | None = None) -> None:
        self.is_active = False
        self.effective_to = at or datetime.now(UTC)
