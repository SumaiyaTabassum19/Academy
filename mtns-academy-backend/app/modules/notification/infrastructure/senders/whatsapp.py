import httpx

from app.core.settings import settings
from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.domain.sender import DeliveryResult, INotificationSender, Recipient


class WhatsAppNotificationSender(INotificationSender):
    channel = NotificationChannel.WHATSAPP

    async def send(
        self,
        notification: Notification,
        recipient: Recipient,
    ) -> DeliveryResult:
        if not recipient.whatsapp_opt_in:
            return DeliveryResult.skipped("recipient has not opted in to WhatsApp notifications")

        if not settings.WHATSAPP_ENABLED:
            return DeliveryResult.skipped("WhatsApp notifications are disabled")

        if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
            return DeliveryResult.skipped("WhatsApp Cloud API credentials are not configured")

        if not recipient.phone:
            return DeliveryResult.skipped("recipient has no phone number")

        # Meta Cloud API expects the international number without a leading '+'.
        phone = recipient.phone.strip().replace(" ", "").lstrip("+")
        if not phone.isdigit():
            return DeliveryResult.skipped("recipient phone number is not valid")

        body = (notification.body or notification.title).strip()
        if not body:
            return DeliveryResult.skipped("notification has no message body")

        version = settings.WHATSAPP_API_VERSION.strip().strip("/")
        phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID.strip()
        url = f"https://graph.facebook.com/{version}/{phone_number_id}/messages"

        headers = {
            "Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": phone,
            "type": "text",
            "text": {
                "preview_url": False,
                "body": body[:4096],
            },
        }

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(url, headers=headers, json=payload)

            if response.is_success:
                data = response.json()
                if data.get("messages"):
                    return DeliveryResult.ok()
                return DeliveryResult.failed("Meta API returned no message receipt")

            # Avoid storing or exposing access tokens in error messages.
            try:
                error = response.json().get("error", {})
                message = error.get("message") or f"Meta API HTTP {response.status_code}"
                code = error.get("code")
                detail = f"{message} (code {code})" if code else message
            except Exception:
                detail = f"Meta API HTTP {response.status_code}"

            return DeliveryResult.failed(detail)

        except Exception as exc:
            return DeliveryResult.failed(f"WhatsApp delivery error: {type(exc).__name__}")
