"""The fan-out gate.

The roadmap's rule for this module: a `scope=global` announcement must produce
**one** row, not one per user. These tests are what stops a future handler from
quietly reintroducing the fan-out.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.pagination import PaginationParams
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope, AnnouncementStatus
from app.modules.announcement.tests.conftest import InMemoryAnnouncementRepository
from app.modules.course_enrollment.domain.entities import CourseEnrollment, EnrollmentStatus, PaymentStatus
from app.modules.notification.domain.entities import NotificationChannel, NotificationStatus
from app.modules.notification.tests.test_dispatch import InMemoryNotificationRepository
from app.modules.notification.use_cases.feed import GetFeedUseCase

READERS = tuple(range(1, 5_001))


class StubEnrollmentRepository:
    """Only `list_all` is exercised; the feed never writes."""

    def __init__(self, enrollments: list[CourseEnrollment] | None = None) -> None:
        self._enrollments = enrollments or []

    async def list_all(
        self,
        course_id: int | None = None,
        student_id: int | None = None,
        enrollment_status: EnrollmentStatus | None = None,
        payment_status: PaymentStatus | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[CourseEnrollment], int]:
        items = [e for e in self._enrollments if student_id is None or e.student_id == student_id]
        if enrollment_status is not None:
            items = [e for e in items if e.enrollment_status is enrollment_status]
        return items, len(items)


async def _publish(repo: InMemoryAnnouncementRepository, **kwargs) -> Announcement:
    announcement = await repo.create(Announcement(**kwargs))
    announcement.publish()
    return await repo.update(announcement)


def _feed(
    notifications: InMemoryNotificationRepository,
    announcements: InMemoryAnnouncementRepository,
    enrollments: object | None = None,
) -> GetFeedUseCase:
    return GetFeedUseCase(
        notification_repo=notifications,
        announcement_repo=announcements,
        enrollment_repo=enrollments or StubEnrollmentRepository(),  # type: ignore[arg-type]
    )


@pytest.fixture
def notifications() -> InMemoryNotificationRepository:
    return InMemoryNotificationRepository()


@pytest.fixture
def announcements() -> InMemoryAnnouncementRepository:
    return InMemoryAnnouncementRepository()


@pytest.mark.asyncio
async def test_a_global_announcement_writes_one_row_not_one_per_user(notifications, announcements) -> None:
    """The gate. Five thousand readers, one row."""
    await _publish(announcements, title="Eid holiday", body="Closed Monday.", scope=AnnouncementScope.GLOBAL)

    assert len(announcements._store) == 1
    assert len(notifications.store) == 0, "a broadcast must not queue per-recipient notifications"

    feed = _feed(notifications, announcements)
    for reader in (READERS[0], READERS[len(READERS) // 2], READERS[-1]):
        page = await feed.execute(user_id=reader)
        assert [i.title for i in page.items] == ["Eid holiday"]

    assert len(announcements._store) == 1, "reading a broadcast must not materialise a copy"
    assert len(notifications.store) == 0


@pytest.mark.asyncio
async def test_the_feed_unions_personal_messages_with_broadcasts(notifications, announcements) -> None:
    from app.modules.notification.tests.test_dispatch import StubUserRepository, _user
    from app.modules.notification.use_cases.dispatch import NotificationDispatcher

    dispatcher = NotificationDispatcher(repo=notifications, user_repo=StubUserRepository(_user()))  # type: ignore[arg-type]
    queued = await dispatcher.queue(
        recipient_id=7, channel=NotificationChannel.IN_APP, type="payment.succeeded", title="Payment received"
    )
    assert queued is not None
    await dispatcher.deliver(queued.notification)
    await _publish(announcements, title="Eid holiday", body="Closed Monday.", scope=AnnouncementScope.GLOBAL)

    page = await _feed(notifications, announcements).execute(user_id=7)

    assert {i.source for i in page.items} == {"notification", "announcement"}
    assert page.total == 2


@pytest.mark.asyncio
async def test_the_feed_is_newest_first_across_both_sources(notifications, announcements) -> None:
    old = await _publish(announcements, title="Old news", body="…", scope=AnnouncementScope.GLOBAL)
    old.published_at = datetime.now(UTC) - timedelta(days=3)
    await announcements.update(old)
    new = await _publish(announcements, title="Fresh news", body="…", scope=AnnouncementScope.GLOBAL)
    new.published_at = datetime.now(UTC)
    await announcements.update(new)

    page = await _feed(notifications, announcements).execute(user_id=7)

    assert [i.title for i in page.items] == ["Fresh news", "Old news"]


@pytest.mark.asyncio
async def test_a_draft_announcement_is_invisible(notifications, announcements) -> None:
    await announcements.create(
        Announcement(title="Not ready", body="…", scope=AnnouncementScope.GLOBAL, status=AnnouncementStatus.DRAFT)
    )

    page = await _feed(notifications, announcements).execute(user_id=7)
    assert page.items == []


@pytest.mark.asyncio
async def test_a_course_announcement_reaches_only_enrolled_students(notifications, announcements) -> None:
    await _publish(announcements, title="Class moved", body="…", scope=AnnouncementScope.COURSE_ONLY, course_id=42)
    enrolled = StubEnrollmentRepository(
        [CourseEnrollment(course_id=42, student_id=7, enrollment_status=EnrollmentStatus.ACTIVE)]
    )

    assert [i.title for i in (await _feed(notifications, announcements, enrolled).execute(user_id=7)).items] == [
        "Class moved"
    ]
    assert (await _feed(notifications, announcements).execute(user_id=8)).items == [], (
        "a student not on the course must not see its announcement"
    )


@pytest.mark.asyncio
async def test_a_cancelled_enrolment_stops_delivering_course_announcements(notifications, announcements) -> None:
    await _publish(announcements, title="Class moved", body="…", scope=AnnouncementScope.COURSE_ONLY, course_id=42)
    cancelled = StubEnrollmentRepository(
        [CourseEnrollment(course_id=42, student_id=7, enrollment_status=EnrollmentStatus.CANCELLED)]
    )

    page = await _feed(notifications, announcements, cancelled).execute(user_id=7)
    assert page.items == []


@pytest.mark.asyncio
async def test_an_admin_scoped_announcement_is_hidden_from_learners(notifications, announcements) -> None:
    await _publish(announcements, title="Ops notice", body="…", scope=AnnouncementScope.ADMIN_DASHBOARD)
    feed = _feed(notifications, announcements)

    assert (await feed.execute(user_id=7)).items == []
    assert [i.title for i in (await feed.execute(user_id=7, include_admin_scope=True)).items] == ["Ops notice"]


@pytest.mark.asyncio
async def test_unread_only_returns_personal_messages_alone(notifications, announcements) -> None:
    """Broadcasts have no per-user read state, so they cannot claim to be unread."""
    await _publish(announcements, title="Eid holiday", body="…", scope=AnnouncementScope.GLOBAL)

    page = await _feed(notifications, announcements).execute(user_id=7, unread_only=True)
    assert page.items == []


@pytest.mark.asyncio
async def test_an_undelivered_notification_is_not_in_the_feed(notifications, announcements) -> None:
    """A queued-but-unsent row is in flight, not yet news."""
    from app.modules.notification.tests.test_dispatch import StubUserRepository, _user
    from app.modules.notification.use_cases.dispatch import NotificationDispatcher

    dispatcher = NotificationDispatcher(repo=notifications, user_repo=StubUserRepository(_user()))  # type: ignore[arg-type]
    queued = await dispatcher.queue(recipient_id=7, channel=NotificationChannel.IN_APP, type="t", title="In flight")
    assert queued is not None and queued.notification.status is NotificationStatus.PENDING

    page = await _feed(notifications, announcements).execute(user_id=7)
    assert page.items == []
