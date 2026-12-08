from app.core.sms import ISmsProvider, get_sms_provider
from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.domain.sender import DeliveryResult, INotificationSender, Recipient

# Aggregators bill per 160-character segment, so a long body is truncated rather
# than silently costing several messages.
MAX_SMS_LENGTH = 320


class SmsNotificationSender(INotificationSender):
    channel = NotificationChannel.SMS

    def __init__(self, provider: ISmsProvider | None = None) -> None:
        self._provider = provider or get_sms_provider()

    async def send(self, notification: Notification, recipient: Recipient) -> DeliveryResult:
        if not recipient.phone:
            return DeliveryResult.skipped("recipient has no phone number")

        text = notification.body or notification.title
        if len(text) > MAX_SMS_LENGTH:
            text = text[: MAX_SMS_LENGTH - 1] + "…"

        try:
            sent = await self._provider.send(recipient.phone, text)
        except Exception as exc:
            return DeliveryResult.failed(str(exc))
        return DeliveryResult.ok() if sent else DeliveryResult.skipped("SMS provider not configured")
