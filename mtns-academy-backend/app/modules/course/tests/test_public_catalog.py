"""What the anonymous catalogue does and does not expose.

The single most important assertion here is that no lesson `video_url` survives
serialisation. A course page is trivially scrapable â€” a lesson URL served on it
is a lesson URL served to everyone, and the paywall stops meaning anything.
"""

import json
from decimal import Decimal

import pytest

from app.core.money import Currency
from app.core.pagination import PaginationParams
from app.modules.course.api.public_schemas import (
    PublicCourseDetail,
    PublicCourseSummary,
    PublicLesson,
    _public_curriculum,
)
from app.modules.course.domain.entities import Course, CoursePrice, CourseStatus
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.domain.interfaces import IPublicCourseRepository
from app.modules.course.use_cases.public_catalog import GetPublicCourseUseCase, ListPublicCoursesUseCase

SECRET_URL = "https://cdn.example.com/private/lesson-1.m3u8"

CURRICULUM = {
    "modules": [
        {
            "id": "m1",
            "title": "Foundations",
            "order": 0,
            "classes": [
                {
                    "id": "c1",
                    "title": "Getting started",
                    "order": 0,
                    "video_url": SECRET_URL,
                    "topics": [{"id": "t1", "title": "Setup", "order": 0}],
                },
                {"id": "c2", "title": "First steps", "order": 1, "video_url": SECRET_URL, "topics": []},
            ],
        },
        {"id": "m0", "title": "Welcome", "order": 1, "classes": []},
    ]
}


def _course(**overrides) -> Course:
    defaults = dict(
        id=1,
        uuid="course-1",
        name="HSC Physics",
        slug="hsc-physics",
        description="Full syllabus.",
        category_names=["Sciences"],
        content=CURRICULUM,
        demo_video_url="https://cdn.example.com/public/demo.mp4",
        duration=600,
        status=CourseStatus.PUBLISHED,
        is_published=True,
        created_by=42,
        teaching_assistant=43,
        instructor=44,
        meta={"internal_note": "do not show anyone"},
    )
    return Course(**{**defaults, **overrides})


class StubPublicRepo(IPublicCourseRepository):
    def __init__(self, courses: list[Course]) -> None:
        self.courses = courses

    async def get_published_by_slug(self, slug: str) -> Course | None:
        return next((c for c in self.courses if c.slug == slug), None)

    async def list_published(
        self,
        category_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[Course], int]:
        return self.courses, len(self.courses)


class StubPriceRepo:
    def __init__(self, price: CoursePrice | None) -> None:
        self.price = price
        self.calls = 0

    async def get_active_for_course(self, course_id: int) -> CoursePrice | None:
        self.calls += 1
        return self.price


def test_no_lesson_video_url_survives_serialisation() -> None:
    """The gate. Serialise the whole detail response and search the raw JSON."""
    detail = PublicCourseDetail.from_entity(_course())
    payload = json.dumps(detail.model_dump(mode="json"))
    curriculum_payload = json.dumps([m.model_dump(mode="json") for m in detail.curriculum])

    assert SECRET_URL not in payload
    # Checked against the curriculum specifically: `demo_video_url` legitimately
    # contains the substring "video_url", and it is meant to be here.
    assert "video_url" not in curriculum_payload
    assert "public/demo.mp4" in payload


def test_the_lesson_model_has_no_video_field_at_all() -> None:
    """Not "set to None" â€” absent. A field that does not exist cannot be
    populated by a later change to the mapper."""
    assert "video_url" not in PublicLesson.model_fields


def test_the_curriculum_still_shows_what_a_buyer_gets() -> None:
    modules = _public_curriculum(_course())

    assert [m.title for m in modules] == ["Foundations", "Welcome"]
    assert [lesson.title for lesson in modules[0].lessons] == ["Getting started", "First steps"]
    assert modules[0].lessons[0].topic_count == 1


def test_internal_fields_are_absent_from_the_public_detail() -> None:
    fields = set(PublicCourseDetail.model_fields)

    assert not fields & {"created_by", "teaching_assistant", "instructor", "meta", "is_published", "status"}


def test_the_catalogue_row_carries_no_curriculum() -> None:
    """Twenty courses on a page must not mean twenty full syllabi."""
    assert "curriculum" not in PublicCourseSummary.model_fields


def test_a_malformed_curriculum_degrades_to_empty_rather_than_raising() -> None:
    """Content is JSONB written by admins; the public page must not 500 on it."""
    for bad in (None, "not a dict", {"modules": "not a list"}, {"modules": [None, 5, "x"]}):
        assert _public_curriculum(_course(content=bad)) == []


def test_modules_come_back_in_order() -> None:
    assert [m.order for m in _public_curriculum(_course())] == [0, 1]


@pytest.mark.asyncio
async def test_an_unpublished_slug_is_a_404_not_a_redirect() -> None:
    use_case = GetPublicCourseUseCase(StubPublicRepo([]), StubPriceRepo(None))  # type: ignore[arg-type]

    with pytest.raises(CourseNotFoundError):
        await use_case.execute("hsc-physics")


@pytest.mark.asyncio
async def test_a_course_with_no_active_price_is_still_listed() -> None:
    """A free course, or one whose price is not set yet, must not vanish."""
    use_case = ListPublicCoursesUseCase(StubPublicRepo([_course()]), StubPriceRepo(None))  # type: ignore[arg-type]

    page = await use_case.execute()
    assert page.total == 1
    assert page.items[0].price is None


@pytest.mark.asyncio
async def test_the_advertised_price_is_the_total_a_buyer_pays() -> None:
    price = CoursePrice(
        course_id=1, actual_price=Decimal("5000.00"), discount_price=Decimal("4000.00"), currency=Currency.BDT
    )
    use_case = GetPublicCourseUseCase(StubPublicRepo([_course()]), StubPriceRepo(price))  # type: ignore[arg-type]

    priced = await use_case.execute("hsc-physics")
    detail = PublicCourseDetail.from_entity(priced.course, priced.price)

    assert detail.price is not None
    assert detail.price.discount_price == Decimal("4000.00")
    assert detail.price.total_price == price.breakdown().total_amount


def test_the_public_price_carries_no_internal_identifier() -> None:
    """A quote is frozen onto the enrollment at checkout, not chosen by the
    browser â€” so the browser has no reason to know a price id."""
    from app.modules.course.api.public_schemas import PublicPrice

    assert not set(PublicPrice.model_fields) & {"id", "uuid", "price_id", "course_id"}


def test_public_course_details_only_exposes_allowlisted_metadata() -> None:
    course = _course(meta={
        "internal_note": "do not show anyone",
        "course_details": {
            "level": "  Beginner  ",
            "start_date": "2026-12-01",
            "certificate": True,
            "audience": [" New developers ", "", 42],
            "learning_outcomes": [" Build web apps ", None],
            "materials_included": ["Source code"],
            "features": ["Lifetime access"],
            "unexpected": "secret",
        },
    })

    payload = PublicCourseDetail.from_entity(course).model_dump(mode="json")
    details = payload["course_details"]

    assert details["level"] == "Beginner"
    assert details["start_date"] == "2026-12-01"
    assert details["certificate"] is True
    assert details["audience"] == ["New developers"]
    assert details["learning_outcomes"] == ["Build web apps"]
    assert details["materials_included"] == ["Source code"]
    assert details["features"] == ["Lifetime access"]
    assert "unexpected" not in details
    assert "internal_note" not in json.dumps(payload)
    assert "do not show anyone" not in json.dumps(payload)


def test_public_course_details_are_included_in_catalogue_summary() -> None:
    course = _course(meta={
        "course_details": {
            "level": "Intermediate",
            "audience": ["Existing developers"],
        },
    })

    summary = PublicCourseSummary.from_entity(course)
    assert summary.id == course.id
    assert summary.course_details is not None
    assert summary.course_details.level == "Intermediate"
    assert summary.course_details.audience == ["Existing developers"]


def test_malformed_or_empty_public_course_details_are_omitted() -> None:
    for meta in (
        None,
        "invalid",
        {"course_details": None},
        {"course_details": "invalid"},
        {"course_details": {"level": "  ", "audience": ["", 10]}},
    ):
        detail = PublicCourseDetail.from_entity(_course(meta=meta))
        assert detail.course_details is None


