"""Central SMTP delivery, provider fallback, and delivery audit logging."""

import logging
import re
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

import aiosmtplib
from sqlalchemy import case, select

from app.core.database import AsyncSessionLocal
from app.modules.email.application.encryption import decrypt_email_password
from app.modules.email.infrastructure.persistence.models import (
    EmailDeliveryLogModel,
    EmailProviderConfigModel,
)

logger = logging.getLogger(__name__)


def _clean_error(exc: Exception) -> str:
    message = re.sub(r"[\r\n\t]+", " ", str(exc))
    return message[:1000] or exc.__class__.__name__


async def _write_delivery_log(
    provider: Any,
    recipient: str,
    subject: str,
    status: str,
    error: str | None = None,
) -> None:
    try:
        async with AsyncSessionLocal() as session:
            session.add(
                EmailDeliveryLogModel(
                    provider_config_id=getattr(provider, "id", None),
                    provider_name=getattr(provider, "display_name", "Legacy SMTP"),
                    provider_type=getattr(provider, "provider_type", "custom_smtp"),
                    recipient=recipient,
                    subject=subject[:500],
                    status=status,
                    error_message=error,
                    sent_at=datetime.now(timezone.utc) if status == "sent" else None,
                )
            )
            await session.commit()
    except Exception:
        logger.exception("Could not persist email delivery audit log")


async def send_provider_email(
    provider: Any,
    to_email: str,
    subject: str,
    body_text: str,
    body_html: str | None = None,
    *,
    password_is_encrypted: bool = True,
) -> bool:
    """Attempt one provider and persist its result without logging credentials/body."""
    try:
        password = (
            decrypt_email_password(provider.encrypted_password)
            if password_is_encrypted
            else provider.password
        )

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{provider.from_name} <{provider.from_email}>"
        msg["To"] = to_email
        msg.attach(MIMEText(body_text, "plain"))
        if body_html:
            msg.attach(MIMEText(body_html, "html"))

        security = provider.security_mode
        await aiosmtplib.send(
            msg,
            hostname=provider.host,
            port=provider.port,
            username=provider.username,
            password=password,
            start_tls=security == "starttls",
            use_tls=security == "ssl",
        )
    except Exception as exc:
        safe_error = _clean_error(exc)
        await _write_delivery_log(provider, to_email, subject, "failed", safe_error)
        logger.warning(
            "Email provider %s failed for recipient %s: %s",
            getattr(provider, "display_name", "SMTP"),
            to_email,
            safe_error,
        )
        raise

    await _write_delivery_log(provider, to_email, subject, "sent")
    logger.info(
        "Email sent to %s using provider %s",
        to_email,
        getattr(provider, "display_name", "SMTP"),
    )
    return True


async def get_active_provider_configs() -> list[EmailProviderConfigModel]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(EmailProviderConfigModel)
            .where(
                EmailProviderConfigModel.deleted_at.is_(None),
                EmailProviderConfigModel.enabled.is_(True),
            )
            .order_by(
                case((EmailProviderConfigModel.role == "primary", 0), (EmailProviderConfigModel.role == "backup", 1), else_=2),
                EmailProviderConfigModel.id.asc(),
            )
        )
        return list(result.scalars().all())


async def has_database_provider_configs() -> bool:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(EmailProviderConfigModel.id).where(
                EmailProviderConfigModel.deleted_at.is_(None)
            ).limit(1)
        )
        return result.scalar_one_or_none() is not None

