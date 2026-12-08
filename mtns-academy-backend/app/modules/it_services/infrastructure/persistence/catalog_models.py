import uuid_utils
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ITServiceCatalogModel(Base):
    __tablename__ = "it_service_catalog"
    __table_args__ = (UniqueConstraint("slug", name="uq_it_service_catalog_slug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid_utils.uuid7, server_default=func.uuid_generate_v7())
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    short_title: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str] = mapped_column(String(1000), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    ideal_for: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    deliverables: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    technologies: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class RDServiceCatalogModel(Base):
    __tablename__ = "rd_service_catalog"
    __table_args__ = (UniqueConstraint("slug", name="uq_rd_service_catalog_slug"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[UUID[str]] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid_utils.uuid7, server_default=func.uuid_generate_v7())
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    short_title: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str] = mapped_column(String(1000), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    ideal_for: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    deliverables: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    technologies: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())