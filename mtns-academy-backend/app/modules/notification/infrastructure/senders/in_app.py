from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.domain.sender import DeliveryResult, INotificationSender, Recipient


class InAppNotificationSender(INotificationSender):
    """A no-op sender: for in-app, the stored row *is* the notification.

    It exists so every channel goes through the same dispatch path rather than
    the caller special-casing one of them.
    """

    channel = NotificationChannel.IN_APP

    async def send(self, notification: Notification, recipient: Recipient) -> DeliveryResult:
        return DeliveryResult.ok("stored")
