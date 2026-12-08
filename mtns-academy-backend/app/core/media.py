"""Short-lived signed URLs for protected media.

The public course page is trivially scrapable, so a lesson video must never be
handed out as a durable link. Access is granted as a URL that expires, tied to
the viewer, and signed so neither the expiry nor the target can be edited.

The signature covers the expiry and the viewer as well as the path — signing the
path alone would let anyone extend their own link or pass it to someone else.
"""

import hashlib
import hmac
import time
from dataclasses import dataclass
from urllib.parse import urlencode

from app.core.settings import settings

DEFAULT_TTL_SECONDS = 300


@dataclass(frozen=True)
class SignedMediaUrl:
    url: str
    expires_at: int
    ttl_seconds: int


def _signature(resource: str, user_uuid: str, expires_at: int) -> str:
    payload = f"{resource}|{user_uuid}|{expires_at}".encode()
    return hmac.new(settings.JWT_SECRET_KEY.encode(), payload, hashlib.sha256).hexdigest()


def sign_media_url(resource: str, user_uuid: str, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> SignedMediaUrl:
    """Grant one viewer temporary access to one resource."""
    expires_at = int(time.time()) + ttl_seconds
    query = urlencode({"u": user_uuid, "e": expires_at, "s": _signature(resource, user_uuid, expires_at)})
    separator = "&" if "?" in resource else "?"
    return SignedMediaUrl(url=f"{resource}{separator}{query}", expires_at=expires_at, ttl_seconds=ttl_seconds)


def verify_media_url(resource: str, user_uuid: str, expires_at: int, signature: str) -> bool:
    """Whether a signed URL is intact and still valid.

    Expiry is checked before the signature so an expired-but-valid link is
    rejected, and ``compare_digest`` avoids leaking the signature a byte at a
    time through timing.
    """
    if expires_at < int(time.time()):
        return False
    return hmac.compare_digest(signature, _signature(resource, user_uuid, expires_at))
