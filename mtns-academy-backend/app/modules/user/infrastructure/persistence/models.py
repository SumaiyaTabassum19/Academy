import uuid_utils
from sqlalchemy import UUID, Boolean, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class UserModel(BaseModelMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    uuid: Mapped[UUID[str]] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending_verification")
    is_superuser: Mapped[bool] = mapped_column(default=False, nullable=False)
    two_factor_enabled: Mapped[bool] = mapped_column(default=False, server_default="false", nullable=False)
    whatsapp_opt_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    phone_number_verified: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
