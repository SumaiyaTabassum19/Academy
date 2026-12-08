"""Settle payments the gateway never reported.

IPN delivery is unreliable enough here that this is the normal path, not an
exception path: a student who paid and never got access is the failure mode this
job exists to prevent. Every payment still live past the cutoff is verified
server-to-server — the callback is never the source of truth.

Run from cron every 10-15 minutes::

    uv run python -m app.jobs.reconcile_payments
"""

import asyncio
import logging

from app.core.database import AsyncSessionLocal
from app.core.event_bus import InMemoryEventBus
from app.core.settings import settings
from app.modules.course_enrollment.infrastructure.persistence.repository import SQLAlchemyCourseEnrollmentRepository
from app.modules.payment.api.dependencies import build_confirm_use_case
from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.infrastructure.persistence.repository import (
    SQLAlchemyPaymentEventRepository,
    SQLAlchemyPaymentRepository,
)
from app.modules.payment.use_cases.reconcile_payments import ReconcilePaymentsUseCase, ReconcileResult

logger = logging.getLogger(__name__)


async def run() -> ReconcileResult:
    async with AsyncSessionLocal() as session:
        payment_repo = SQLAlchemyPaymentRepository(session)
        result = await ReconcilePaymentsUseCase(
            payment_repo=payment_repo,
            confirm=build_confirm_use_case(
                payment_repo,
                SQLAlchemyPaymentEventRepository(session),
                SQLAlchemyCourseEnrollmentRepository(session),
                # A standalone process has no app-wide bus; the side effects a
                # settled payment publishes are handled by this job's own commit
                # plus the notification sweep.
                InMemoryEventBus(),
                PaymentProvider(settings.PAYMENT_DEFAULT_PROVIDER),
            ),
        ).execute()
        await session.commit()

    logger.info(
        "Payment reconcile examined=%s settled=%s still_unsettled=%s",
        result.examined,
        result.settled,
        result.still_unsettled,
    )
    return result


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(run())


if __name__ == "__main__":
    main()
