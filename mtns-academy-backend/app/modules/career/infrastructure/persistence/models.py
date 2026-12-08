import uuid_utils

from sqlalchemy import (
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class CareerJobModel(BaseModelMixin, Base):
    __tablename__ = "career_jobs"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_career_jobs_slug"),
        Index("ix_career_jobs_public", "status", "deleted_at"),
        Index("ix_career_jobs_department", "department"),
        Index("ix_career_jobs_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )

    slug: Mapped[str] = mapped_column(String(250), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    department: Mapped[str] = mapped_column(String(200), nullable=False)
    employment_type: Mapped[str] = mapped_column(String(80), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    workplace_type: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="onsite"
    )
    salary_range: Mapped[str | None] = mapped_column(String(150), nullable=True)

    summary: Mapped[str] = mapped_column(String(1000), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    responsibilities: Mapped[str] = mapped_column(Text, nullable=False)
    requirements: Mapped[str] = mapped_column(Text, nullable=False)
    benefits: Mapped[str | None] = mapped_column(Text, nullable=True)

    application_deadline: Mapped[object | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="draft"
    )

    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class CareerApplicationModel(BaseModelMixin, Base):
    __tablename__ = "career_applications"
    __table_args__ = (
        Index("ix_career_applications_job", "job_id"),
        Index("ix_career_applications_status", "status"),
        Index("ix_career_applications_email", "email"),
        Index("ix_career_applications_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )

    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("career_jobs.id", ondelete="RESTRICT"), nullable=False
    )

    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False)
    portfolio_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    cover_letter: Mapped[str] = mapped_column(Text, nullable=False)

    resume_storage_key: Mapped[str] = mapped_column(String(1000), nullable=False)
    resume_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    resume_content_type: Mapped[str] = mapped_column(String(150), nullable=False)
    resume_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="received"
    )
    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)