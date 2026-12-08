
from dataclasses import dataclass
from decimal import Decimal

from app.core.money import Currency
from app.modules.course.domain.entities import CoursePrice
from app.modules.user.domain.entities import User


@dataclass(frozen=True)
class SetCoursePriceCommand:
    course_uuid: str
    actual_price: Decimal
    actor: User
    currency: Currency = Currency.BDT
    discount_price: Decimal | None = None
    vat_percent: Decimal = Decimal("0")
    tax_percent: Decimal = Decimal("0")
    service_charge: Decimal = Decimal("0")


@dataclass(frozen=True)
class GetCoursePriceQuery:
    course_uuid: str
    actor: User


@dataclass(frozen=True)
class CoursePriceResult:
    price: CoursePrice


@dataclass(frozen=True)
class CoursePriceHistoryResult:
    prices: list[CoursePrice]
