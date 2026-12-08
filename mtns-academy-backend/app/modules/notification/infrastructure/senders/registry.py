from app.modules.notification.domain.entities import NotificationChannel
from app.modules.notification.domain.sender import INotificationSender
from app.modules.notification.infrastructure.senders.email import EmailNotificationSender
from app.modules.notification.infrastructure.senders.in_app import InAppNotificationSender
from app.modules.notification.infrastructure.senders.sms import SmsNotificationSender
from app.modules.notification.infrastructure.senders.whatsapp import WhatsAppNotificationSender

_SENDERS: dict[NotificationChannel, INotificationSender] = {
    NotificationChannel.IN_APP: InAppNotificationSender(),
    NotificationChannel.EMAIL: EmailNotificationSender(),
    NotificationChannel.SMS: SmsNotificationSender(),
    NotificationChannel.WHATSAPP: WhatsAppNotificationSender(),
}


def get_sender(channel: NotificationChannel) -> INotificationSender:
    return _SENDERS[channel]
