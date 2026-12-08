"""Request and response schemas for email provider management."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


ProviderType = Literal["gmail", "outlook", "zoho", "custom_smtp"]
SecurityMode = Literal["starttls", "ssl", "none"]
ProviderRole = Literal["primary", "backup", "none"]


class EmailProviderCreate(BaseModel):
    provider_type: ProviderType
    display_name: str = Field(min_length=1, max_length=120)
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(default=587, ge=1, le=65535)
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1)
    from_email: EmailStr
    from_name: str = Field(default="MTNS Academy", min_length=1, max_length=150)
    security_mode: SecurityMode = "starttls"
    enabled: bool = True
    role: ProviderRole = "none"


class EmailProviderUpdate(BaseModel):
    provider_type: ProviderType | None = None
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    host: str | None = Field(default=None, min_length=1, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = None
    from_email: EmailStr | None = None
    from_name: str | None = Field(default=None, min_length=1, max_length=150)
    security_mode: SecurityMode | None = None
    enabled: bool | None = None
    role: ProviderRole | None = None


class EmailProviderResponse(BaseModel):
    uuid: UUID
    provider_type: ProviderType
    display_name: str
    host: str
    port: int
    username: str
    from_email: EmailStr
    from_name: str
    security_mode: SecurityMode
    enabled: bool
    role: ProviderRole
    password_configured: bool = True


class EmailTestRequest(BaseModel):
    to_email: EmailStr


class EmailTestResponse(BaseModel):
    sent: bool
    message: str


class EmailDeliveryLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: UUID
    provider_name: str
    provider_type: str
    recipient: str
    subject: str
    status: Literal["sent", "failed"]
    error_message: str | None
    attempted_at: datetime
    sent_at: datetime | None
