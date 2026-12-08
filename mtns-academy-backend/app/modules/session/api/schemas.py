from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.session.domain.entities import UserSession


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: str
    device_label: str | None
    user_agent: str | None
    ip_address: str | None
    last_active_at: datetime | None
    created_at: datetime | None
    expires_at: datetime | None
    revoked_at: datetime | None
    revoked_reason: str | None = None
    is_current: bool = False

    @classmethod
    def from_entity(
        cls, session: UserSession, current_session_uuid: str | None = None, include_admin_fields: bool = False
    ) -> SessionResponse:
        return cls(
            uuid=session.uuid or "",
            device_label=session.device_label,
            user_agent=session.user_agent,
            ip_address=session.ip_address,
            last_active_at=session.last_active_at,
            created_at=session.created_at,
            expires_at=session.expires_at,
            revoked_at=session.revoked_at,
            revoked_reason=session.revoked_reason if include_admin_fields else None,
            is_current=bool(current_session_uuid) and session.uuid == current_session_uuid,
        )


SessionListResponse = PaginatedResponse[SessionResponse]


class RevokeSessionResponse(BaseModel):
    message: str = Field(description="Confirmation that the session was revoked.")


class RevokeOtherSessionsResponse(BaseModel):
    revoked_count: int = Field(description="How many other devices were signed out.")
