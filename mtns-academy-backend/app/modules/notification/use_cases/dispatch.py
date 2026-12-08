"""Queueing and delivering notifications.

**Persist first, deliver second.** The row is written in the same transaction as
whatever triggered it, so a crash between the trigger and the send cannot lose
the message. Delivery happens afterwards and may fail freely — a `pending` row
is picked up by the sweep.

This is at-least-once delivery without adding a broker. If throughput ever
passes roughly 50 messages a minute, swap the sweep for a worker; the port makes
that a one-file change.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.core.settings import settings
from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.domain.interfaces import INotificationRepository
from app.modules.notification.domain.sender import Recipient
from app.modules.notification.infrastructure.senders.registry import get_sender
from app.modules.user.domain.interfaces import IUserRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class QueuedNotification:
    notification: Notification
    duplicate: bool = False


@dataclass(frozen=True)
class DispatchResult:
    examined: int
    delivered: int
    failed: int


class NotificationDispatcher:
    def __init__(self, repo: INotificationRepository, user_repo: IUserRepository) -> None:
        self.repo = repo
        self.user_repo = user_repo

    async def queue(
        self,
        recipient_id: int,
        channel: NotificationChannel,
        type: str,
        title: str,
        body: str = "",
        payload: dict[str, object] | None = None,
        dedupe_key: str | None = None,
    ) -> QueuedNotification | None:
        """Write the notification. Returns None when it is a duplicate."""
        created = await self.repo.create(
            Notification(
                recipient_id=recipient_id,
                channel=channel,
                type=type,
                title=title,
                body=body,
                payload=payload or {},
                dedupe_key=dedupe_key,
            )
        )
        if created is None:
            return None
        return QueuedNotification(notification=created)

    async def deliver(self, notification: Notification) -> bool:
        """Attempt delivery once and record the outcome.

        Never raises: a provider outage must not propagate into whatever
        triggered the message.
        """
        recipient = await self._recipient(notification.recipient_id)
        if recipient is None:
            notification.mark_failed("recipient no longer exists")
            await self.repo.update(notification)
            return False

        try:
            result = await get_sender(notification.channel).send(notification, recipient)
        except Exception as exc:
            logger.exception("Delivering notification %s failed", notification.uuid)
            notification.mark_failed(str(exc))
            await self.repo.update(notification)
            return False

        if result.delivered:
            notification.mark_sent()
        else:
            notification.mark_failed(result.detail)
        await self.repo.update(notification)
        return result.delivered

    async def sweep(self, limit: int = 100) -> DispatchResult:
        """Retry anything still undelivered, up to the attempt cap."""
        cutoff = datetime.now(UTC) - timedelta(minutes=settings.NOTIFICATION_RETRY_AFTER_MINUTES)
        pending = await self.repo.list_pending(cutoff, settings.NOTIFICATION_MAX_ATTEMPTS, limit=limit)

        delivered = 0
        for notification in pending:
            if await self.deliver(notification):
                delivered += 1

        return DispatchResult(examined=len(pending), delivered=delivered, failed=len(pending) - delivered)

    async def _recipient(self, user_id: int) -> Recipient | None:
        user = await self.user_repo.get_by_id(user_id)
        if user is None:
            return None
        return Recipient(
            user_id=user_id,
            email=user.email.value if user.email else None,
            phone=user.phone_number.value if user.phone_number else None,
            whatsapp_opt_in=user.whatsapp_opt_in,
            name=f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username,
        )
