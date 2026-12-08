"""Purchase gating on lesson video.

The PRD's "all video unlocks after purchase" is enforced here. These tests are
the difference between that being true and being an intention.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.event_bus import InMemoryEventBus
from app.core.media import verify_media_url
from app.modules.course.domain.entities import Course
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    LessonProgress,
    LessonProgressStatus,
    PaymentStatus,
    PaymentType,
)
from app.modules.course_enrollment.domain.exceptions import LessonAccessDeniedError, LessonNotFoundError
from app.modules.course_enrollment.domain.interfaces import ILessonProgressRepository
from app.modules.course_enrollment.use_cases.lesson_access import LessonAccessUseCase, has_access, lesson_keys

CONTENT: dict[str, object] = {
    "modules": [
        {
            "id": "mod-1",
            "title": "Intro",
            "order": 0,
            "classes": [
                {"id": "lesson-a", "title": "A", "order": 0, "video_url": "https://cdn/a.m3u8"},
                {"id": "lesson-b", "title": "B", "order": 1, "video_url": "https://cdn/b.m3u8"},
            ],
        },
        {
            "id": "mod-2",
            "title": "Deep dive",
            "order": 1,
            "classes": [{"id": "lesson-c", "title": "C", "order": 0, "video_url": "https://cdn/c.m3u8"}],
        },
    ]
}


class InMemoryProgressRepository(ILessonProgressRepository):
    def __init__(self) -> None:
        self.store: dict[tuple[int, str], LessonProgress] = {}

    async def upsert(self, progress: LessonProgress) -> LessonProgress:
        self.store[(progress.enrollment_id, progress.lesson_key)] = progress
        return progress

    async def list_for_enrollment(self, enrollment_id: int) -> list[LessonProgress]:
        return [p for (e, _), p in self.store.items() if e == enrollment_id]

    async def completed_count(self, enrollment_id: int) -> int:
        return sum(
            1 for (e, _), p in self.store.items() if e == enrollment_id and p.status is LessonProgressStatus.COMPLETED
        )


@pytest.fixture
def progress_repo() -> InMemoryProgressRepository:
    return InMemoryProgressRepository()


def _enrollment(**kwargs) -> CourseEnrollment:
    defaults = dict(
        course_id=1,
        student_id=7,
        uuid="enr-1",
        payment_type=PaymentType.PAID,
        payment_status=PaymentStatus.PAID,
        total_amount=Decimal("1000.00"),
    )
    defaults.update(kwargs)
    enrollment = CourseEnrollment(**defaults)  # type: ignore[arg-type]
    enrollment.id = 1
    enrollment.activate()
    return enrollment


async def _setup(course_repo, enrollment_repo, enrollment: CourseEnrollment | None = None):
    course = await course_repo.create(Course(name="Gated", slug="gated", content=CONTENT))
    enrollment = enrollment or _enrollment()
    enrollment.course_id = course.id
    await enrollment_repo.create(enrollment)
    return course


def _use_case(enrollment_repo, course_repo, progress_repo) -> LessonAccessUseCase:
    return LessonAccessUseCase(
        enrollment_repo=enrollment_repo,
        course_repo=course_repo,
        progress_repo=progress_repo,
        event_bus=InMemoryEventBus(),
    )


def test_lesson_keys_uses_stable_ids_not_positions() -> None:
    """Reordering a module must not reassign anyone's progress."""
    assert lesson_keys(CONTENT) == ["lesson-a", "lesson-b", "lesson-c"]
    assert lesson_keys(None) == []
    assert lesson_keys({"modules": "not a list"}) == []


def test_access_requires_an_active_paid_enrolment() -> None:
    assert has_access(_enrollment()) is True

    unpaid = _enrollment(payment_status=PaymentStatus.PENDING)
    assert has_access(unpaid) is False

    free = _enrollment(payment_type=PaymentType.FREE, payment_status=PaymentStatus.PENDING)
    assert has_access(free) is True

    cancelled = _enrollment()
    cancelled.cancel()
    assert has_access(cancelled) is False

    expired = _enrollment(expires_at=datetime.now(UTC) - timedelta(days=1))
    assert has_access(expired) is False


@pytest.mark.asyncio
async def test_a_paid_learner_gets_a_short_lived_signed_url(enrollment_repo, course_repo, progress_repo) -> None:
    course = await _setup(course_repo, enrollment_repo)

    result = await _use_case(enrollment_repo, course_repo, progress_repo).playback(
        course.uuid, "lesson-a", student_id=7, viewer_uuid="viewer-1"
    )

    assert result.ttl_seconds <= 300, "a lesson link must not be durable"
    assert "s=" in result.playback_url and "e=" in result.playback_url
    assert verify_media_url("https://cdn/a.m3u8", "viewer-1", result.expires_at, result.playback_url.split("s=")[1])


@pytest.mark.asyncio
async def test_an_unpaid_learner_is_refused(enrollment_repo, course_repo, progress_repo) -> None:
    course = await _setup(course_repo, enrollment_repo, _enrollment(payment_status=PaymentStatus.PENDING))

    with pytest.raises(LessonAccessDeniedError):
        await _use_case(enrollment_repo, course_repo, progress_repo).playback(
            course.uuid, "lesson-a", student_id=7, viewer_uuid="viewer-1"
        )


@pytest.mark.asyncio
async def test_a_refunded_enrolment_loses_access_immediately(enrollment_repo, course_repo, progress_repo) -> None:
    """A refund cancels the enrollment, and that must revoke video at once."""
    refunded = _enrollment()
    refunded.payment_status = PaymentStatus.REFUNDED
    refunded.cancel()
    course = await _setup(course_repo, enrollment_repo, refunded)

    with pytest.raises(LessonAccessDeniedError):
        await _use_case(enrollment_repo, course_repo, progress_repo).playback(
            course.uuid, "lesson-a", student_id=7, viewer_uuid="viewer-1"
        )


@pytest.mark.asyncio
async def test_someone_else_cannot_watch(enrollment_repo, course_repo, progress_repo) -> None:
    course = await _setup(course_repo, enrollment_repo)

    with pytest.raises(LessonAccessDeniedError):
        await _use_case(enrollment_repo, course_repo, progress_repo).playback(
            course.uuid, "lesson-a", student_id=999, viewer_uuid="stranger"
        )


@pytest.mark.asyncio
async def test_an_unknown_lesson_key_is_refused(enrollment_repo, course_repo, progress_repo) -> None:
    course = await _setup(course_repo, enrollment_repo)
    use_case = _use_case(enrollment_repo, course_repo, progress_repo)

    for bad_key in ("lesson-zzz", "", "nonsense", "mod-1"):
        with pytest.raises(LessonNotFoundError):
            await use_case.playback(course.uuid, bad_key, student_id=7, viewer_uuid="viewer-1")


@pytest.mark.asyncio
async def test_progress_counts_completions_once(enrollment_repo, course_repo, progress_repo) -> None:
    course = await _setup(course_repo, enrollment_repo)
    use_case = _use_case(enrollment_repo, course_repo, progress_repo)

    first = await use_case.complete_lesson(course.uuid, "lesson-a", student_id=7)
    assert first.total_lessons == 3
    assert first.completed_lessons == 1
    assert first.percent == 33

    # Completing the same lesson again must not inflate the count.
    repeat = await use_case.complete_lesson(course.uuid, "lesson-a", student_id=7)
    assert repeat.completed_lessons == 1

    await use_case.complete_lesson(course.uuid, "lesson-b", student_id=7)
    final = await use_case.complete_lesson(course.uuid, "lesson-c", student_id=7)
    assert final.completed_lessons == 3
    assert final.percent == 100
