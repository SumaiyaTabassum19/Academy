import logging
from types import SimpleNamespace

from app.core.settings import settings
from app.modules.email.application.delivery import (
    get_active_provider_configs,
    has_database_provider_configs,
    send_provider_email,
)

logger = logging.getLogger(__name__)

OTP_EMAIL_SUBJECT = "Your MTNS Academy OTP"

OTP_EMAIL_BODY_TEMPLATE = """\
Hi,

Your one-time password for MTNS Academy is:

    {code}

This code expires in {expiry_minutes} minutes. Do not share this code with anyone.

— MTNS Academy
"""


def smtp_configured() -> bool:
    """Synchronous legacy environment SMTP configuration check."""
    return all([
        settings.SMTP_HOST,
        settings.SMTP_USER,
        settings.SMTP_PASSWORD,
        settings.SMTP_FROM_EMAIL,
    ])


async def send_email(
    to_email: str,
    subject: str,
    body_text: str,
    body_html: str | None = None,
) -> bool:
    """Send through configured database providers with Primary/Backup fallback.

    If no database provider exists, legacy environment SMTP settings are used.
    If database profiles exist but are all disabled, sending is skipped.
    """
    if await has_database_provider_configs():
        providers = await get_active_provider_configs()
        if not providers:
            logger.warning(
                "Email provider profiles exist but none are enabled; skipping %s",
                to_email,
            )
            return False
    else:
        if not smtp_configured():
            logger.warning("SMTP is not configured; skipping email to %s", to_email)
            return False

        providers = [
            SimpleNamespace(
                id=None,
                display_name="Legacy SMTP",
                provider_type="custom_smtp",
                host=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                from_email=str(settings.SMTP_FROM_EMAIL),
                from_name=settings.SMTP_FROM_NAME,
                security_mode="starttls",
            )
        ]

    last_error: Exception | None = None
    for provider in providers:
        try:
            return await send_provider_email(
                provider,
                to_email,
                subject,
                body_text,
                body_html,
                password_is_encrypted=not isinstance(provider, SimpleNamespace),
            )
        except Exception as exc:
            last_error = exc
            continue

    if last_error is not None:
        raise last_error

    return False


async def send_otp_email(
    to_email: str,
    code: str,
    expiry_minutes: int = 5,
) -> bool:
    """Send an OTP using the central email delivery service."""
    return await send_email(
        to_email,
        OTP_EMAIL_SUBJECT,
        OTP_EMAIL_BODY_TEMPLATE.format(
            code=code,
            expiry_minutes=expiry_minutes,
        ),
    )

