"""Settling payments the gateway never told us about.

IPN delivery in this market is unreliable enough that a sweep is the norm, not
an exception path. Anything still live past the cutoff is verified directly.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.core.settings import settings
from app.modules.payment.domain.interfaces import IPaymentRepository
from app.modules.payment.use_cases.confirm_payment import ConfirmPaymentUseCase

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReconcileResult:
    examined: int
    settled: int
    still_unsettled: int


class ReconcilePaymentsUseCase:
    def __init__(self, payment_repo: IPaymentRepository, confirm: ConfirmPaymentUseCase) -> None:
        self.payment_repo = payment_repo
        self.confirm = confirm

    async def execute(self, limit: int = 100) -> ReconcileResult:
        cutoff = datetime.now(UTC) - timedelta(minutes=settings.PAYMENT_STUCK_AFTER_MINUTES)
        stuck = await self.payment_repo.list_stuck(cutoff, limit=limit)

        settled = 0
        for payment in stuck:
            assert payment.id is not None
            try:
                result = await self.confirm.settle(payment.id)
                if result.payment.is_terminal:
                    settled += 1
            except Exception:
                # One unreachable gateway must not stop the sweep.
                logger.exception("Could not reconcile payment %s", payment.uuid)

        return ReconcileResult(examined=len(stuck), settled=settled, still_unsettled=len(stuck) - settled)
