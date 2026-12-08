"""Dedicated sender for Meta-approved WhatsApp Authentication Templates."""
import httpx

from app.core.settings import settings
from app.modules.notification.domain.sender import DeliveryResult


async def send_whatsapp_otp(phone_number: str, code: str) -> DeliveryResult:
    if not settings.WHATSAPP_ENABLED or not settings.WHATSAPP_OTP_ENABLED:
        return DeliveryResult.skipped("WhatsApp OTP is disabled")

    if not settings.WHATSAPP_ACCESS_TOKEN or not settings.WHATSAPP_PHONE_NUMBER_ID:
        return DeliveryResult.failed("WhatsApp Cloud API credentials are missing")

    template_name = settings.WHATSAPP_OTP_TEMPLATE_NAME.strip()
    if not template_name:
        return DeliveryResult.failed("Authentication Template is not configured")

    phone = phone_number.strip().replace(" ", "").replace("-", "").lstrip("+")
    if not phone.isdigit():
        return DeliveryResult.failed("Recipient phone number is invalid")

    version = settings.WHATSAPP_API_VERSION.strip().strip("/")
    url = f"https://graph.facebook.com/{version}/{settings.WHATSAPP_PHONE_NUMBER_ID.strip()}/messages"

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": settings.WHATSAPP_OTP_TEMPLATE_LANGUAGE.strip()},
            "components": [{
                "type": "body",
                "parameters": [{"type": "text", "text": code}],
            }],
        },
    }
    headers = {
        "Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(url, headers=headers, json=payload)

        if response.is_success:
            if response.json().get("messages"):
                return DeliveryResult.ok()
            return DeliveryResult.failed("Meta API returned no message receipt")

        try:
            error = response.json().get("error", {})
            message = error.get("message") or f"Meta API HTTP {response.status_code}"
            error_code = error.get("code")
            detail = f"{message} (code {error_code})" if error_code else message
        except Exception:
            detail = f"Meta API HTTP {response.status_code}"

        return DeliveryResult.failed(detail)

    except Exception as exc:
        return DeliveryResult.failed(f"WhatsApp delivery error: {type(exc).__name__}")
