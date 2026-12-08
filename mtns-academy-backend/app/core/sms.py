"""SMS delivery.

Bangladeshi aggregators (SSL Wireless, BulkSMS BD, Alpha Net) all expose the same
shape — an HTTP call carrying an api key, a msisdn and a message — so one generic
adapter covers them, with the endpoint and parameter names in settings.

Unconfigured means a no-op that logs, mirroring the email path: a missing
credential must not fail the request that triggered the message.
"""

import logging
from abc import ABC, abstractmethod

import httpx

from app.core.settings import settings

logger = logging.getLogger(__name__)


class ISmsProvider(ABC):
    @abstractmethod
    async def send(self, msisdn: str, message: str) -> bool:
        """Deliver one SMS. Returns False when unconfigured or refused."""


class LogSmsProvider(ISmsProvider):
    """Writes the message to the log instead of sending it. The default."""

    async def send(self, msisdn: str, message: str) -> bool:
        logger.info("SMS (not sent, no provider configured) to %s: %s", msisdn, message)
        return False


class HttpSmsProvider(ISmsProvider):
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client

    async def send(self, msisdn: str, message: str) -> bool:
        if not settings.SMS_BASE_URL or not settings.SMS_API_KEY:
            logger.warning("SMS provider is not configured — skipping message to %s", msisdn)
            return False

        params = {
            "api_key": settings.SMS_API_KEY,
            "senderid": settings.SMS_SENDER_ID,
            "msisdn": msisdn,
            "smstext": message,
        }
        try:
            if self._client is not None:
                response = await self._client.get(settings.SMS_BASE_URL, params=params)
            else:
                async with httpx.AsyncClient(timeout=15) as client:
                    response = await client.get(settings.SMS_BASE_URL, params=params)
            response.raise_for_status()
        except Exception:
            logger.exception("SMS delivery to %s failed", msisdn)
            return False
        return True


def get_sms_provider() -> ISmsProvider:
    if settings.SMS_PROVIDER == "http" and settings.SMS_BASE_URL:
        return HttpSmsProvider()
    return LogSmsProvider()
