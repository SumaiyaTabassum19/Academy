"""The delivery port.

One adapter per channel. Every adapter **degrades quietly when unconfigured**
rather than raising: an unset SMTP host or SMS key means a developer machine, and
a missing credential must not turn a successful checkout into a 500. The
notification row is still written either way, so nothing is lost — it stays
``pending`` and the dispatch sweep retries it once the credential exists.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.modules.notification.domain.entities import Notification, NotificationChannel


@dataclass(frozen=True)
class Recipient:
    """Where to reach someone, resolved once by the caller.

    Passed in rather than looked up per adapter so a single notification does not
    fan out into one user query per channel.
    """

    user_id: int
    email: str | None = None
    phone: str | None = None
    whatsapp_opt_in: bool = False
    name: str = ""


@dataclass(frozen=True)
class DeliveryResult:
    delivered: bool
    detail: str = ""

    @classmethod
    def ok(cls, detail: str = "") -> DeliveryResult:
        return cls(delivered=True, detail=detail)

    @classmethod
    def skipped(cls, reason: str) -> DeliveryResult:
        """Not an error — the channel is simply not configured here."""
        return cls(delivered=True, detail=f"skipped: {reason}")

    @classmethod
    def failed(cls, reason: str) -> DeliveryResult:
        return cls(delivered=False, detail=reason)


class INotificationSender(ABC):
    channel: NotificationChannel

    @abstractmethod
    async def send(self, notification: Notification, recipient: Recipient) -> DeliveryResult:
        """Attempt delivery. Must not raise for a missing configuration."""
