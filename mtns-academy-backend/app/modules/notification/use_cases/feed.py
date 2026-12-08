"""The in-app feed: personal notifications unioned with announcements.

**A global announcement is one row, read by everyone — never one row per user.**
Fanning it out would write a near-identical row for every account and grow with
the user base; a single announcement addressed to 50,000 students would cost
50,000 inserts and 50,000 rows forever. So the announcement row *is* the record,
and the feed reads it directly, filtered to what this reader may see.

Per-recipient rows stay for genuinely personal events — a payment receipt, a
counselling approval — where the row count is bounded by what actually happened
to that one person.

Announcements carry no per-user read state in this version. Marking one read is
a per-*interaction* row rather than per-user fan-out, so it is affordable when
it is wanted, but it is a table this feature does not need yet.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from app.core.pagination import PaginationParams
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope
from app.modules.announcement.domain.interfaces import IAnnouncementRepository
from app.modules.course_enrollment.domain.entities import EnrollmentStatus
from app.modules.course_enrollment.domain.interfaces import ICourseEnrollmentRepository
from app.modules.notification.domain.entities import Notification, NotificationStatus
from app.modules.notification.domain.interfaces import INotificationRepository

# Scopes any signed-in reader sees regardless of enrolment. ADMIN_DASHBOARD is
# deliberately absent: it is added only for a staff reader.
LEARNER_SCOPES = (AnnouncementScope.GLOBAL, AnnouncementScope.STUDENT_DASHBOARD, AnnouncementScope.COURSE_ONLY)


@dataclass(frozen=True)
class FeedItem:
    """One entry in the feed, from either source."""

    source: str  # "notification" | "announcement"
    uuid: str
    type: str
    title: str
    body: str
    payload: dict[str, object]
    created_at: datetime
    read_at: datetime | None = None

    @classmethod
    def from_notification(cls, notification: Notification) -> FeedItem:
        return cls(
            source="notification",
            uuid=notification.uuid or "",
            type=notification.type,
            title=notification.title,
            body=notification.body,
            payload=notification.payload,
            created_at=notification.created_at or datetime.now(UTC),
            read_at=notification.read_at,
        )

    @classmethod
    def from_announcement(cls, announcement: Announcement) -> FeedItem:
        return cls(
            source="announcement",
            uuid=announcement.uuid or "",
            type=f"announcement.{announcement.scope.value}",
            title=announcement.title,
            body=announcement.body,
            payload={"scope": announcement.scope.value, "course_id": announcement.course_id},
            created_at=announcement.published_at or announcement.created_at or datetime.now(UTC),
        )


@dataclass(frozen=True)
class FeedPage:
    items: list[FeedItem]
    total: int
    offset: int
    limit: int


class GetFeedUseCase:
    def __init__(
        self,
        notification_repo: INotificationRepository,
        announcement_repo: IAnnouncementRepository,
        enrollment_repo: ICourseEnrollmentRepository,
    ) -> None:
        self.notification_repo = notification_repo
        self.announcement_repo = announcement_repo
        self.enrollment_repo = enrollment_repo

    async def execute(
        self,
        user_id: int,
        unread_only: bool = False,
        include_admin_scope: bool = False,
        pagination: PaginationParams = PaginationParams(),
    ) -> FeedPage:
        notifications, notification_total = await self.notification_repo.list_for_recipient(
            user_id, unread_only=unread_only, pagination=PaginationParams(offset=0, limit=_OVERFETCH)
        )
        items = [FeedItem.from_notification(n) for n in notifications if n.status is not NotificationStatus.PENDING]

        announcement_total = 0
        if not unread_only:
            # Announcements have no per-user read state, so "unread only" cannot
            # include them without claiming a read state that does not exist.
            scopes = LEARNER_SCOPES + ((AnnouncementScope.ADMIN_DASHBOARD,) if include_admin_scope else ())
            course_ids = await self._enrolled_course_ids(user_id)
            announcements, announcement_total = await self.announcement_repo.list_visible_to(
                scopes, course_ids, pagination=PaginationParams(offset=0, limit=_OVERFETCH)
            )
            items.extend(FeedItem.from_announcement(a) for a in announcements)

        # Merged in memory: both sides are capped at _OVERFETCH, and a single
        # reader's feed is small. A UNION view is the move if that stops holding.
        items.sort(key=lambda item: item.created_at, reverse=True)
        window = items[pagination.offset : pagination.offset + pagination.limit]
        return FeedPage(
            items=window,
            total=notification_total + announcement_total,
            offset=pagination.offset,
            limit=pagination.limit,
        )

    async def _enrolled_course_ids(self, user_id: int) -> tuple[int, ...]:
        enrollments, _ = await self.enrollment_repo.list_all(
            student_id=user_id,
            enrollment_status=EnrollmentStatus.ACTIVE,
            pagination=PaginationParams(offset=0, limit=_OVERFETCH),
        )
        return tuple(e.course_id for e in enrollments if e.course_id is not None)


_OVERFETCH = 200
