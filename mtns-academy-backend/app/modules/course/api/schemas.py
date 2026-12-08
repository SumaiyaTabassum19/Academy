from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.core.money import Currency
from app.core.pagination import PaginatedResponse
from app.modules.course.domain.entities import Course, CoursePrice, CourseStatus


class CurriculumTopic(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=300)
    order: int = Field(ge=0)


class CurriculumClass(BaseModel):
    """One lesson. ``id`` is also its progress and playback key."""

    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=300)
    order: int = Field(ge=0)
    video_url: str | None = Field(
        default=None, max_length=500, description="Lesson video, released only to entitled learners."
    )
    topics: list[CurriculumTopic] = Field(default_factory=list)


class CurriculumModule(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=300)
    order: int = Field(ge=0)
    classes: list[CurriculumClass] = Field(default_factory=list)


class CreateCourseRequest(BaseModel):
    name: str = Field(min_length=1, max_length=300, description="Course name.")
    category_ids: list[int] = Field(min_length=1, description="IDs of the course categories.")
    description: str | None = Field(default=None, max_length=5000, description="Optional description.")
    instructor: int | None = Field(default=None, description="User ID of the instructor.")
    created_by: int | None = Field(default=None, description="User ID of the creator.")
    teaching_assistant: int | None = Field(default=None, description="User ID of the teaching assistant.")
    curriculum: list[CurriculumModule] | None = Field(default=None, description="Structured course curriculum.")
    duration: int | None = Field(default=None, ge=0, description="Duration in minutes.")
    demo_video_url: str | None = Field(default=None, max_length=500, description="Demo video URL.")
    is_published: bool = Field(default=False, description="Whether the course is published.")
    meta: dict[str, object] | None = Field(default=None, description="Additional metadata as JSON.")


class UpdateCourseRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=300)
    category_ids: list[int] | None = Field(default=None, description="Replace all category assignments.")
    description: str | None = Field(default=None, max_length=5000)
    instructor: int | None = Field(default=None)
    created_by: int | None = Field(default=None)
    teaching_assistant: int | None = Field(default=None)
    curriculum: list[CurriculumModule] | None = Field(
        default=None, description="Replace the full curriculum. Omit to leave unchanged."
    )
    duration: int | None = Field(default=None, ge=0)
    demo_video_url: str | None = Field(default=None, max_length=500)
    is_published: bool | None = Field(default=None)
    status: CourseStatus | None = Field(default=None)
    meta: dict[str, object] | None = Field(default=None)


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    name: str
    slug: str
    description: str | None
    category_ids: list[int]
    category_names: list[str]
    instructor: int | None
    created_by: int | None
    teaching_assistant: int | None
    curriculum: list[CurriculumModule] | None
    duration: int | None
    demo_video_url: str | None
    published_at: datetime | None
    is_published: bool
    status: CourseStatus
    meta: dict[str, object] | None
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_entity(cls, course: Course) -> CourseResponse:
        curriculum: list[CurriculumModule] | None = None
        raw = course.content
        if isinstance(raw, dict):
            modules = raw.get("modules")
            if isinstance(modules, list):
                try:
                    curriculum = [CurriculumModule.model_validate(m) for m in modules]
                except Exception:
                    curriculum = None
        return cls(
            uuid=course.uuid or "",
            name=course.name,
            slug=course.slug,
            description=course.description,
            category_ids=course.category_ids,
            category_names=course.category_names,
            instructor=course.instructor,
            created_by=course.created_by,
            teaching_assistant=course.teaching_assistant,
            curriculum=curriculum,
            duration=course.duration,
            demo_video_url=course.demo_video_url,
            published_at=course.published_at,
            is_published=course.is_published,
            status=course.status,
            meta=course.meta,
            created_at=course.created_at,
            updated_at=course.updated_at,
        )


CourseListResponse = PaginatedResponse[CourseResponse]


class SetCoursePriceRequest(BaseModel):
    actual_price: Decimal = Field(ge=0, decimal_places=2, description="List price before any discount.")
    currency: Currency = Field(default=Currency.BDT, description="ISO currency code.")
    discount_price: Decimal | None = Field(
        default=None, ge=0, decimal_places=2, description="Sale price. Must not exceed the list price."
    )
    vat_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100, description="VAT rate applied to the base.")
    tax_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100, description="Tax rate applied to the base.")
    service_charge: Decimal = Field(default=Decimal("0"), ge=0, description="Flat charge added to the total.")


class PriceBreakdownResponse(BaseModel):
    """What a student would pay right now, itemised."""

    currency: str
    unit_price: Decimal
    discount_amount: Decimal
    vat_amount: Decimal
    tax_amount: Decimal
    service_charge_amount: Decimal
    total_amount: Decimal


class CoursePriceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    currency: str
    actual_price: Decimal
    discount_price: Decimal | None
    vat_percent: Decimal
    tax_percent: Decimal
    service_charge: Decimal
    is_active: bool
    effective_from: datetime | None
    effective_to: datetime | None
    breakdown: PriceBreakdownResponse

    @classmethod
    def from_entity(cls, price: CoursePrice) -> CoursePriceResponse:
        b = price.breakdown()
        return cls(
            uuid=price.uuid or "",
            currency=price.currency.value,
            actual_price=price.actual_price,
            discount_price=price.discount_price,
            vat_percent=price.vat_percent,
            tax_percent=price.tax_percent,
            service_charge=price.service_charge,
            is_active=price.is_active,
            effective_from=price.effective_from,
            effective_to=price.effective_to,
            breakdown=PriceBreakdownResponse(
                currency=b.currency.value,
                unit_price=b.unit_price,
                discount_amount=b.discount_amount,
                vat_amount=b.vat_amount,
                tax_amount=b.tax_amount,
                service_charge_amount=b.service_charge_amount,
                total_amount=b.total_amount,
            ),
        )


class CoursePriceHistoryResponse(BaseModel):
    items: list[CoursePriceResponse]


class CourseAssignmentUserResponse(BaseModel):
    """Safe public information for an assigned instructor or TA."""

    uuid: str
    first_name: str | None
    last_name: str | None
    username: str
    email: str
    status: str


class CourseAssignmentCandidatesResponse(BaseModel):
    instructors: list[CourseAssignmentUserResponse]
    teaching_assistants: list[CourseAssignmentUserResponse]


class CourseAssignmentsResponse(BaseModel):
    course_uuid: str
    instructors: list[CourseAssignmentUserResponse]
    teaching_assistants: list[CourseAssignmentUserResponse]


class ReplaceCourseAssignmentsRequest(BaseModel):
    instructor_uuids: list[str] = Field(default_factory=list)
    teaching_assistant_uuids: list[str] = Field(default_factory=list)
