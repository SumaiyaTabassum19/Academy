"""Extracting device identity from an inbound request.

The values here are descriptive only — shown to the user on their device list.
Nothing derived from a request header is ever used to authorize anything.
"""

from dataclasses import dataclass

from fastapi import Request

from app.core.settings import settings

_BROWSERS = [("Edg/", "Edge"), ("OPR/", "Opera"), ("Chrome/", "Chrome"), ("Firefox/", "Firefox"), ("Safari/", "Safari")]
_PLATFORMS = [
    ("Windows NT", "Windows"),
    ("Android", "Android"),
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("Mac OS X", "macOS"),
    ("Macintosh", "macOS"),
    ("Linux", "Linux"),
]


@dataclass(frozen=True)
class DeviceInfo:
    user_agent: str | None = None
    ip_address: str | None = None
    device_label: str | None = None


def get_client_ip(request: Request) -> str | None:
    """Best-effort client IP, honouring proxy headers when configured.

    ``X-Forwarded-For`` is client-controlled if the app is reachable without
    its proxy, so this is gated on ``TRUST_PROXY_HEADERS`` and the result is
    never used for authorization.
    """
    if settings.TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()[:45]
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()[:45]
    return request.client.host if request.client else None


def get_user_agent(request: Request) -> str | None:
    agent = request.headers.get("user-agent")
    return agent[:512] if agent else None


def derive_device_label(user_agent: str | None) -> str:
    """A short human label such as "Chrome on macOS" for the device list.

    Order matters: Edge and Opera both claim Chrome, and Chrome claims Safari,
    so the more specific tokens are checked first.
    """
    if not user_agent:
        return "Unknown device"

    browser = next((name for token, name in _BROWSERS if token in user_agent), None)
    platform = next((name for token, name in _PLATFORMS if token in user_agent), None)

    if browser and platform:
        return f"{browser} on {platform}"
    if browser:
        return browser
    if platform:
        return platform
    return "Unknown device"


def device_from_request(request: Request) -> DeviceInfo:
    agent = get_user_agent(request)
    return DeviceInfo(user_agent=agent, ip_address=get_client_ip(request), device_label=derive_device_label(agent))
