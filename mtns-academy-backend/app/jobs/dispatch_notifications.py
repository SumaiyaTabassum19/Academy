"""Retry notifications that were queued but never delivered.

The row is written in the same transaction as whatever triggered it, so nothing
is lost to a crash mid-send; this sweep is what turns that into at-least-once
delivery without adding a broker.

Run from cron every few minutes::

    uv run python -m app.jobs.dispatch_notifications

Also reachable as ``POST /api/v1/notifications/dispatch`` for an operator who
wants to force a pass. Exits non-zero only on an unhandled error, so a failed
delivery does not page anyone — a permanently failing message stops on its own
at ``NOTIFICATION_MAX_ATTEMPTS``.
"""

import asyncio
import logging

from app.core.database import AsyncSessionLocal
from app.modules.notification.infrastructure.persistence.repository import SQLAlchemyNotificationRepository
from app.modules.notification.use_cases.dispatch import DispatchResult, NotificationDispatcher
from app.modules.user.infrastructure.persistence.repository import SQLAlchemyUserRepository

logger = logging.getLogger(__name__)


async def run(limit: int = 100) -> DispatchResult:
    async with AsyncSessionLocal() as session:
        dispatcher = NotificationDispatcher(
            repo=SQLAlchemyNotificationRepository(session), user_repo=SQLAlchemyUserRepository(session)
        )
        result = await dispatcher.sweep(limit=limit)
        await session.commit()

    logger.info(
        "Notification sweep examined=%s delivered=%s failed=%s", result.examined, result.delivered, result.failed
    )
    return result


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(run())


if __name__ == "__main__":
    main()
