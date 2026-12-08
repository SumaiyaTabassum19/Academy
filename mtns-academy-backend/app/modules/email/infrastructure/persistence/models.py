"""Email provider configuration and delivery audit models."""

import uuid

import uuid_utils
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class EmailProviderConfigModel(BaseModelMixin, Base):
    __tablename__ = "email_provider_configs"
    __table_args__ = (
        CheckConstraint(
            "provider_type IN ('gmail', 'outlook', 'zoho', 'custom_smtp')",
            name="ck_email_provider_type",
        ),
        CheckConstraint(
            "security_mode IN ('starttls', 'ssl', 'none')",
            name="ck_email_provider_security_mode",
        ),
        CheckConstraint(
            "role IN ('primary', 'backup', 'none')",
            name="ck_email_provider_role",
        ),
        CheckConstraint("port BETWEEN 1 AND 65535", name="ck_email_provider_port"),
        Index(
            "uq_email_provider_one_primary",
            "role",
            unique=True,
            postgresql_where=text("role = 'primary' AND deleted_at IS NULL"),
        ),
        Index(
            "uq_email_provider_one_backup",
            "role",
            unique=True,
            postgresql_where=text("role = 'backup' AND deleted_at IS NULL"),
        ),
        Index("ix_email_provider_enabled", "enabled"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False, default=587)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_password: Mapped[str] = mapped_column(Text, nullable=False)
    from_email: Mapped[str] = mapped_column(String(255), nullable=False)
    from_name: Mapped[str] = mapped_column(String(150), nullable=False, default="MTNS Academy")
    security_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="starttls")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="none", server_default="none")


class EmailDeliveryLogModel(BaseModelMixin, Base):
    __tablename__ = "email_delivery_logs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('sent', 'failed')",
            name="ck_email_delivery_status",
        ),
        Index("ix_email_delivery_attempted_at", "attempted_at"),
        Index("ix_email_delivery_status_attempted", "status", "attempted_at"),
        Index("ix_email_delivery_recipient", "recipient"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    provider_config_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("email_provider_configs.id", ondelete="SET NULL"),
        nullable=True,
    )
    provider_name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False)
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
