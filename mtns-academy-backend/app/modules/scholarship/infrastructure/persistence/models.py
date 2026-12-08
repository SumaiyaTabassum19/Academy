import uuid_utils
from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, BaseModelMixin


class ScholarshipModel(BaseModelMixin, Base):
    __tablename__ = "scholarships"
    __table_args__ = (
        Index("ix_scholarships_slug", "slug", unique=True),
        Index("ix_scholarships_public", "is_published", "deleted_at"),
        Index("ix_scholarships_country", "country"),
        Index("ix_scholarships_opportunity_type", "opportunity_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    slug: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    provider: Mapped[str] = mapped_column(String(300), nullable=False)
    country: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    funding_type: Mapped[str] = mapped_column(String(150), nullable=False)
    opportunity_type: Mapped[str] = mapped_column(String(150), nullable=False)
    degree_levels: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    eligible_nationalities: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    fields_of_study: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    deadline: Mapped[object | None] = mapped_column(Date, nullable=True)
    start_date: Mapped[object | None] = mapped_column(Date, nullable=True)
    benefits: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    eligibility: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    required_documents: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    application_steps: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    faqs: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="'[]'")
    application_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    official_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")



class ScholarshipApplicationModel(BaseModelMixin, Base):
    __tablename__ = "scholarship_applications"
    __table_args__ = (
        Index("ix_scholarship_applications_student", "student_id"),
        Index("ix_scholarship_applications_scholarship", "scholarship_id"),
        Index("ix_scholarship_applications_status", "status"),
        UniqueConstraint(
            "scholarship_id", "student_id",
            name="uq_scholarship_applications_scholarship_student",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uuid: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), unique=True, nullable=False,
        default=uuid_utils.uuid7,
        server_default=func.uuid_generate_v7(),
    )
    scholarship_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scholarships.id", ondelete="RESTRICT"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(40), nullable=False)
    education_level: Mapped[str] = mapped_column(String(150), nullable=False)
    institution: Mapped[str] = mapped_column(String(250), nullable=False)
    field_of_study: Mapped[str] = mapped_column(String(200), nullable=False)
    graduation_year: Mapped[int] = mapped_column(Integer, nullable=False)
    motivation_statement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="submitted"
    )
    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
