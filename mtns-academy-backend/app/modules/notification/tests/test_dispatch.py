"""Queueing, delivery, deduplication, and the fan-out trap."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.pagination import PaginationParams
from app.modules.notification.domain.entities import Notification, NotificationChannel, NotificationStatus
from app.modules.notification.domain.interfaces import INotificationRepository
from app.modules.notification.domain.sender import DeliveryResult, Recipient
from app.modules.notification.use_cases.dispatch import NotificationDispatcher
from app.modules.user.domain.entities import User
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber


class InMemoryNotificationRepository(INotificationRepository):
    def __init__(self) -> None:
        self.store: dict[int, Notification] = {}
        self._keys: set[str] = set()
        self._next_id = 1

    async def create(self, notification: Notification) -> Notification | None:
        # Mirrors the unique constraint on dedupe_key.
        if notification.dedupe_key is not None:
            if notification.dedupe_key in self._keys:
                return None
            self._keys.add(notification.dedupe_key)
        notification.id = self._next_id
        self._next_id += 1
        notification.uuid = f"notif-{notification.id}"
        notification.created_at = notification.created_at or datetime.now(UTC)
        self.store[notification.id] = notification
        return notification

    async def update(self, notification: Notification) -> Notification:
        assert notification.id is not None
        self.store[notification.id] = notification
        return notification

    async def get_by_uuid(self, uuid: str) -> Notification | None:
        return next((n for n in self.store.values() if n.uuid == uuid), None)

    async def list_for_recipient(
        self, recipient_id: int, unread_only: bool = False, pagination: PaginationParams = PaginationParams()
    ) -> tuple[list[Notification], int]:
        items = [n for n in self.store.values() if n.recipient_id == recipient_id]
        if unread_only:
            items = [n for n in items if n.status is not NotificationStatus.READ]
        return items[pagination.offset : pagination.offset + pagination.limit], len(items)

    async def unread_count(self, recipient_id: int) -> int:
        return sum(
            1 for n in self.store.values() if n.recipient_id == recipient_id and n.status is not NotificationStatus.READ
        )

    async def mark_all_read(self, recipient_id: int) -> int:
        updated = 0
        for n in self.store.values():
            if n.recipient_id == recipient_id and n.status is not NotificationStatus.READ:
                n.mark_read()
                updated += 1
        return updated

    async def list_pending(self, older_than: datetime, max_attempts: int, limit: int = 100) -> list[Notification]:
        return [
            n
            for n in self.store.values()
            if n.status in (NotificationStatus.PENDING, NotificationStatus.FAILED)
            and n.attempt_count < max_attempts
            and (n.created_at or datetime.now(UTC)) < older_than
        ][:limit]


class StubUserRepository:
    def __init__(self, user: User | None) -> None:
        self._user = user

    async def get_by_id(self, user_id: int) -> User | None:
        return self._user


def _user(email: str | None = "learner@example.com", phone: str | None = "+8801700000000") -> User:
    return User(
        id=7,
        uuid="user-7",
        email=Email(email) if email else None,  # type: ignore[arg-type]
        hashed_password=HashedPassword("h"),
        phone_number=PhoneNumber(phone) if phone else None,  # type: ignore[arg-type]
        username="learner",
    )


@pytest.fixture
def repo() -> InMemoryNotificationRepository:
    return InMemoryNotificationRepository()


def _dispatcher(repo, user: User | None = None) -> NotificationDispatcher:
    return NotificationDispatcher(repo=repo, user_repo=StubUserRepository(user or _user()))  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_queuing_persists_before_any_delivery_is_attempted(repo) -> None:
    """The row exists first, so a crash mid-send cannot lose the message."""
    result = await _dispatcher(repo).queue(
        recipient_id=7, channel=NotificationChannel.IN_APP, type="payment.succeeded", title="Payment received"
    )

    assert result is not None
    assert result.notification.status is NotificationStatus.PENDING
    assert result.notification.sent_at is None


@pytest.mark.asyncio
async def test_a_replayed_event_does_not_send_a_second_copy(repo) -> None:
    dispatcher = _dispatcher(repo)
    args = dict(
        recipient_id=7,
        channel=NotificationChannel.EMAIL,
        type="payment.succeeded",
        title="Payment received",
        dedupe_key="payment.succeeded:pay-1:email",
    )

    first = await dispatcher.queue(**args)  # type: ignore[arg-type]
    second = await dispatcher.queue(**args)  # type: ignore[arg-type]

    assert first is not None
    assert second is None, "a duplicate dedupe key must not queue a second message"
    assert len(repo.store) == 1


@pytest.mark.asyncio
async def test_in_app_delivery_marks_sent(repo) -> None:
    queued = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.IN_APP, type="t", title="Hello")
    assert queued is not None

    assert await _dispatcher(repo).deliver(queued.notification) is True
    assert queued.notification.status is NotificationStatus.SENT


@pytest.mark.asyncio
async def test_an_unconfigured_channel_is_not_a_failure(repo, monkeypatch) -> None:
    """No SMTP on a developer machine must not mark the message failed."""

    async def no_database_provider_configs():
        return False

    monkeypatch.setattr("app.core.email.has_database_provider_configs", no_database_provider_configs)
    monkeypatch.setattr("app.core.email.smtp_configured", lambda: False)

    queued = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.EMAIL, type="t", title="Hello")
    assert queued is not None

    delivered = await _dispatcher(repo).deliver(queued.notification)

    assert delivered is True
    assert queued.notification.status is NotificationStatus.SENT


@pytest.mark.asyncio
async def test_a_recipient_missing_a_channel_address_is_skipped(repo) -> None:
    user_without_phone = _user(phone=None)
    queued = await _dispatcher(repo, user_without_phone).queue(
        recipient_id=7, channel=NotificationChannel.SMS, type="t", title="Hello"
    )
    assert queued is not None

    delivered = await _dispatcher(repo, user_without_phone).deliver(queued.notification)
    assert delivered is True


@pytest.mark.asyncio
async def test_a_deleted_recipient_marks_the_message_failed(repo) -> None:
    queued = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.EMAIL, type="t", title="Hello")
    assert queued is not None

    delivered = await NotificationDispatcher(
        repo=repo,
        user_repo=StubUserRepository(None),  # type: ignore[arg-type]
    ).deliver(queued.notification)

    assert delivered is False
    assert queued.notification.status is NotificationStatus.FAILED
    assert queued.notification.attempt_count == 1


@pytest.mark.asyncio
async def test_a_provider_that_raises_does_not_propagate(repo, monkeypatch) -> None:
    """A provider outage must not surface in the request that triggered it."""
    queued = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.EMAIL, type="t", title="Hello")
    assert queued is not None

    async def exploding(notification, recipient) -> DeliveryResult:
        raise ConnectionError("smtp is gone")

    from app.modules.notification.infrastructure.senders import registry

    monkeypatch.setattr(registry.get_sender(NotificationChannel.EMAIL), "send", exploding)

    delivered = await _dispatcher(repo).deliver(queued.notification)
    assert delivered is False
    assert queued.notification.status is NotificationStatus.FAILED


@pytest.mark.asyncio
async def test_the_sweep_retries_only_aged_undelivered_messages(repo) -> None:
    old = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.IN_APP, type="t", title="Old")
    fresh = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.IN_APP, type="t", title="Fresh")
    assert old and fresh
    old.notification.created_at = datetime.now(UTC) - timedelta(hours=1)

    result = await _dispatcher(repo).sweep()

    assert result.examined == 1, "a message queued a moment ago is still in flight"
    assert result.delivered == 1
    assert old.notification.status is NotificationStatus.SENT
    assert fresh.notification.status is NotificationStatus.PENDING


@pytest.mark.asyncio
async def test_the_sweep_gives_up_after_the_attempt_cap(repo, monkeypatch) -> None:
    monkeypatch.setattr("app.core.settings.settings.NOTIFICATION_MAX_ATTEMPTS", 2)
    queued = await _dispatcher(repo).queue(recipient_id=7, channel=NotificationChannel.IN_APP, type="t", title="Doomed")
    assert queued is not None
    queued.notification.created_at = datetime.now(UTC) - timedelta(hours=1)
    queued.notification.attempt_count = 2
    queued.notification.status = NotificationStatus.FAILED

    result = await _dispatcher(repo).sweep()
    assert result.examined == 0, "a message past the cap must not be retried forever"


def test_recipient_carries_every_channel_address() -> None:
    """Resolved once by the caller, so one notification is not one query per channel."""
    recipient = Recipient(user_id=7, email="a@b.c", phone="+880", name="Learner")
    assert recipient.email and recipient.phone
