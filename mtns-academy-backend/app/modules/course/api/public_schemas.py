"""What an anonymous visitor sees of a course.

Deliberately separate types rather than the admin schemas with fields hidden.
`created_by`, `teaching_assistant`, `meta`, `is_published` and `status` are not
on these models at all, so a field added to the admin response later cannot
appear here by accident.

The load-bearing rule is `_public_curriculum`: the course page must show what a
buyer gets â€” module and lesson titles â€” while `video_url` is stripped from every
lesson. The public course page is trivially scrapable, so a lesson URL served
here is a lesson URL served to everyone. Entitled learners get one from
`/enrollments/courses/{uuid}/lessons/{key}/playback`, signed and short-lived.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.money import Currency
from app.core.pagination import PaginatedResponse
from app.modules.course.domain.entities import Course, CoursePrice


class PublicLesson(BaseModel):
    """A lesson as a shopper sees it: it exists, it is called this, and it is
    this far in. No `video_url` field exists on this model."""

    id: str
    title: str
    order: int
    topic_count: int = 0


class PublicModule(BaseModel):
    id: str
    title: str
    order: int
    lessons: list[PublicLesson] = Field(default_factory=list)


def _public_curriculum(course: Course) -> list[PublicModule]:
    raw = course.content
    if not isinstance(raw, dict):
        return []
    modules = raw.get("modules")
    if not isinstance(modules, list):
        return []

    out: list[PublicModule] = []
    for module in modules:
        if not isinstance(module, dict):
            continue
        classes = module.get("classes")
        lessons = [
            PublicLesson(
                id=str(lesson.get("id", "")),
                title=str(lesson.get("title", "")),
                order=int(lesson.get("order", 0) or 0),
                topic_count=len(lesson["topics"]) if isinstance(lesson.get("topics"), list) else 0,
            )
            for lesson in (classes if isinstance(classes, list) else [])
            if isinstance(lesson, dict)
        ]
        out.append(
            PublicModule(
                id=str(module.get("id", "")),
                title=str(module.get("title", "")),
                order=int(module.get("order", 0) or 0),
                lessons=lessons,
            )
        )
    return sorted(out, key=lambda m: m.order)


class PublicPrice(BaseModel):
    """The advertised price. Carries no internal price id â€” a quote is frozen
    onto the enrollment at checkout, not chosen by the browser."""

    currency: Currency
    actual_price: Decimal
    discount_price: Decimal | None = None
    total_price: Decimal

    @classmethod
    def from_entity(cls, price: CoursePrice) -> PublicPrice:
        breakdown = price.breakdown()
        return cls(
            currency=price.currency,
            actual_price=price.actual_price,
            discount_price=price.discount_price,
            total_price=breakdown.total_amount,
        )


class PublicCourseDetails(BaseModel):
    """Allowlisted course information safe for anonymous visitors."""

    image_url: str | None = None
    level: str | None = None
    start_date: str | None = None
    certificate: bool | None = None
    audience: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)
    materials_included: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)


def _clean_public_text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _clean_public_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    ]


def _public_course_details(course: Course) -> PublicCourseDetails | None:
    meta = course.meta
    if not isinstance(meta, dict):
        return None

    raw = meta.get("course_details")
    if not isinstance(raw, dict):
        return None

    image_url = _clean_public_text(raw.get("image_url"))
    level = _clean_public_text(raw.get("level"))
    start_date = _clean_public_text(raw.get("start_date"))
    certificate = raw.get("certificate")
    if not isinstance(certificate, bool):
        certificate = None

    audience = _clean_public_list(raw.get("audience"))
    learning_outcomes = _clean_public_list(raw.get("learning_outcomes"))
    materials_included = _clean_public_list(raw.get("materials_included"))
    features = _clean_public_list(raw.get("features"))

    if not any((
        image_url, level, start_date, certificate is not None,
        audience, learning_outcomes, materials_included, features,
    )):
        return None

    return PublicCourseDetails(
        image_url=image_url,
        level=level,
        start_date=start_date,
        certificate=certificate,
        audience=audience,
        learning_outcomes=learning_outcomes,
        materials_included=materials_included,
        features=features,
    )


class PublicCourseSummary(BaseModel):
    """A catalogue row. No curriculum â€” a page of twenty courses must not ship
    twenty full syllabi."""

    id: int
    uuid: str
    name: str
    slug: str
    description: str | None
    categories: list[str]
    duration: int | None
    demo_video_url: str | None
    published_at: datetime | None
    price: PublicPrice | None = None
    course_details: PublicCourseDetails | None = None
    enrolled_count: int = 0
    average_rating: float | None = None
    review_count: int = 0

    @classmethod
    def from_entity(
        cls, course: Course, price: CoursePrice | None = None,
        enrolled_count: int = 0, average_rating: float | None = None, review_count: int = 0,
    ) -> PublicCourseSummary:
        return cls(
            id=course.id,
            uuid=course.uuid or "",
            name=course.name,
            slug=course.slug,
            description=course.description,
            categories=course.category_names,
            duration=course.duration,
            # The demo is meant to be public; that is what makes it a demo.
            demo_video_url=course.demo_video_url,
            published_at=course.published_at,
            price=PublicPrice.from_entity(price) if price else None,
            course_details=_public_course_details(course),
            enrolled_count=enrolled_count,
            average_rating=average_rating,
            review_count=review_count,
        )


class PublicCourseDetail(BaseModel):
    uuid: str
    name: str
    slug: str
    description: str | None
    categories: list[str]
    curriculum: list[PublicModule]
    lesson_count: int
    duration: int | None
    demo_video_url: str | None
    published_at: datetime | None
    price: PublicPrice | None = None
    course_details: PublicCourseDetails | None = None
    enrolled_count: int = 0
    average_rating: float | None = None
    review_count: int = 0

    @classmethod
    def from_entity(
        cls, course: Course, price: CoursePrice | None = None,
        enrolled_count: int = 0, average_rating: float | None = None, review_count: int = 0,
    ) -> PublicCourseDetail:
        curriculum = _public_curriculum(course)
        return cls(
                        uuid=course.uuid or "",
            name=course.name,
            slug=course.slug,
            description=course.description,
            categories=course.category_names,
            curriculum=curriculum,
            lesson_count=sum(len(m.lessons) for m in curriculum),
            duration=course.duration,
            demo_video_url=course.demo_video_url,
            published_at=course.published_at,
            price=PublicPrice.from_entity(price) if price else None,
            course_details=_public_course_details(course),
            enrolled_count=enrolled_count,
            average_rating=average_rating,
            review_count=review_count,
        )


class PublicCategory(BaseModel):
    name: str
    slug: str
    type: str
    description: str | None


PublicCourseListResponse = PaginatedResponse[PublicCourseSummary]
PublicCategoryListResponse = PaginatedResponse[PublicCategory]


