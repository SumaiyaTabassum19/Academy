from app.core.email import send_email
from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.domain.sender import DeliveryResult, INotificationSender, Recipient


class EmailNotificationSender(INotificationSender):
    channel = NotificationChannel.EMAIL

    async def send(self, notification: Notification, recipient: Recipient) -> DeliveryResult:
        if not recipient.email:
            return DeliveryResult.skipped("recipient has no email address")
        try:
            sent = await send_email(recipient.email, notification.title, notification.body)
        except Exception as exc:
            return DeliveryResult.failed(str(exc))
        return DeliveryResult.ok() if sent else DeliveryResult.skipped("SMTP not configured")
