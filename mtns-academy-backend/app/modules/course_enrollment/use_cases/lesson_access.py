"""Deciding whether a learner may watch a lesson, and issuing the link.

The rule the PRD states as "all video unlocks after purchase" reduces to: an
enrollment that is active and paid. A cancelled or refunded enrollment loses
access at the moment it changes, not at the end of a billing period, which is
why this is evaluated per request rather than cached.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from app.core.event_bus import IEventBus
from app.core.media import DEFAULT_TTL_SECONDS, SignedMediaUrl, sign_media_url
from app.modules.course.domain.interfaces import ICourseRepository
from app.modules.course_enrollment.domain.entities import (
    CourseEnrollment,
    EnrollmentStatus,
    LessonProgress,
    LessonProgressStatus,
    PaymentStatus,
    PaymentType,
)
from app.modules.course_enrollment.domain.events import LessonCompletedEvent
from app.modules.course_enrollment.domain.exceptions import (
    CourseEnrollmentNotFoundError,
    LessonAccessDeniedError,
    LessonNotFoundError,
)
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository, ILessonProgressRepository


@dataclass(frozen=True)
class LessonPlaybackResult:
    lesson_key: str
    playback_url: str
    expires_at: int
    ttl_seconds: int


@dataclass(frozen=True)
class CourseProgressResult:
    enrollment_uuid: str
    total_lessons: int
    completed_lessons: int
    percent: int
    lessons: list[LessonProgress]


def _classes(content: dict[str, object] | None) -> list[dict[str, object]]:
    """Every lesson across every module, in declaration order."""
    if not content:
        return []
    modules = content.get("modules")
    if not isinstance(modules, list):
        return []

    lessons: list[dict[str, object]] = []
    for module in modules:
        classes = module.get("classes") if isinstance(module, dict) else None
        if isinstance(classes, list):
            lessons.extend(c for c in classes if isinstance(c, dict) and c.get("id"))
    return lessons


def lesson_keys(content: dict[str, object] | None) -> list[str]:
    """Every addressable lesson key in a course.

    A lesson is addressed by its own ``id``, not by position. Courses have no
    lesson table, but the curriculum already assigns each class a stable id, and
    a positional key would silently reassign a learner's progress to a different
    lesson the moment someone reorders a module.
    """
    return [str(c["id"]) for c in _classes(content)]


def _lesson_at(content: dict[str, object] | None, lesson_key: str) -> dict[str, object] | None:
    return next((c for c in _classes(content) if str(c["id"]) == lesson_key), None)


def has_access(enrollment: CourseEnrollment) -> bool:
    """Whether this enrollment currently entitles the learner to lesson video.

    A free course needs no payment; a paid one must actually be paid. Either way
    the enrollment itself must still be active, so cancelling or refunding
    revokes access immediately.
    """
    if enrollment.enrollment_status is not EnrollmentStatus.ACTIVE:
        return False
    if enrollment.expires_at is not None and enrollment.expires_at < datetime.now(UTC):
        return False
    if enrollment.payment_type is PaymentType.FREE:
        return True
    return enrollment.payment_status is PaymentStatus.PAID


class LessonAccessUseCase:
    def __init__(
        self,
        enrollment_repo: ICourseEnrollmentRepository,
        course_repo: ICourseRepository,
        progress_repo: ILessonProgressRepository,
        event_bus: IEventBus,
    ) -> None:
        self.enrollment_repo = enrollment_repo
        self.course_repo = course_repo
        self.progress_repo = progress_repo
        self.event_bus = event_bus

    async def _entitled_enrollment(
        self, course_uuid: str, student_id: int
    ) -> tuple[CourseEnrollment, dict[str, object]]:
        course = await self.course_repo.get_by_uuid(course_uuid)
        if course is None or course.id is None:
            raise CourseEnrollmentNotFoundError(f"Course '{course_uuid}' not found.")

        enrollment = await self.enrollment_repo.get_by_course_and_student(course.id, student_id)
        if enrollment is None:
            raise LessonAccessDeniedError("You are not enrolled in this course.")
        if not has_access(enrollment):
            raise LessonAccessDeniedError("This course is not currently accessible on your account.")

        return enrollment, dict(course.content or {})

    async def playback(
        self, course_uuid: str, lesson_key: str, student_id: int, viewer_uuid: str
    ) -> LessonPlaybackResult:
        """Issue a short-lived signed URL for one lesson."""
        _, content = await self._entitled_enrollment(course_uuid, student_id)

        lesson = _lesson_at(content, lesson_key)
        if lesson is None:
            raise LessonNotFoundError(f"Lesson '{lesson_key}' does not exist in this course.")

        source = lesson.get("video_url") or lesson.get("url")
        if not source:
            raise LessonNotFoundError(f"Lesson '{lesson_key}' has no video.")

        signed: SignedMediaUrl = sign_media_url(str(source), viewer_uuid, ttl_seconds=DEFAULT_TTL_SECONDS)
        return LessonPlaybackResult(
            lesson_key=lesson_key, playback_url=signed.url, expires_at=signed.expires_at, ttl_seconds=signed.ttl_seconds
        )

    async def complete_lesson(self, course_uuid: str, lesson_key: str, student_id: int) -> CourseProgressResult:
        enrollment, content = await self._entitled_enrollment(course_uuid, student_id)
        if _lesson_at(content, lesson_key) is None:
            raise LessonNotFoundError(f"Lesson '{lesson_key}' does not exist in this course.")

        assert enrollment.id is not None
        progress = LessonProgress(
            enrollment_id=enrollment.id, lesson_key=lesson_key, status=LessonProgressStatus.COMPLETED
        )
        progress.complete()
        await self.progress_repo.upsert(progress)

        await self.event_bus.publish(
            LessonCompletedEvent(enrollment_uuid=enrollment.uuid or "", lesson_key=lesson_key, student_id=student_id)
        )
        return await self.progress(course_uuid, student_id)

    async def progress(self, course_uuid: str, student_id: int) -> CourseProgressResult:
        enrollment, content = await self._entitled_enrollment(course_uuid, student_id)
        assert enrollment.id is not None

        total = len(lesson_keys(content))
        lessons = await self.progress_repo.list_for_enrollment(enrollment.id)
        completed = sum(1 for p in lessons if p.status is LessonProgressStatus.COMPLETED)

        return CourseProgressResult(
            enrollment_uuid=enrollment.uuid or "",
            total_lessons=total,
            completed_lessons=completed,
            percent=round(completed / total * 100) if total else 0,
            lessons=lessons,
        )
