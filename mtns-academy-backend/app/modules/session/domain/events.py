from dataclasses import dataclass


@dataclass(frozen=True)
class SessionStartedEvent:
    session_uuid: str
    user_id: int
    device_label: str | None
    ip_address: str | None


@dataclass(frozen=True)
class SessionRevokedEvent:
    session_uuid: str
    user_id: int
    reason: str
