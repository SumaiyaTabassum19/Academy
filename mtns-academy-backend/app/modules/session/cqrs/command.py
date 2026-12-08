from dataclasses import dataclass


@dataclass(frozen=True)
class RevokeSessionCommand:
    uuid: str
    requester_user_id: int
    allow_any: bool = False


@dataclass(frozen=True)
class RevokeOtherSessionsCommand:
    user_id: int
    except_session_uuid: str | None = None
