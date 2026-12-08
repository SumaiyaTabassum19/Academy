from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_authenticated_user
from app.core.database import get_db
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository
from app.modules.scholarship.infrastructure.persistence.models import (
    ScholarshipApplicationModel,
    ScholarshipModel,
)
from app.modules.user.domain.entities import User

router = APIRouter(
    prefix="/scholarship-applications",
    tags=["scholarship-applications"],
)

ApplicationStatus = Literal[
    "submitted", "under_review", "shortlisted", "accepted", "rejected"
]


class ScholarshipApplicationCreate(BaseModel):
    scholarship_uuid: UUID
    full_name: str = Field(min_length=2, max_length=200)
    email: str = Field(min_length=5, max_length=320)
    phone_number: str = Field(min_length=5, max_length=40)
    education_level: str = Field(min_length=2, max_length=150)
    institution: str = Field(min_length=2, max_length=250)
    field_of_study: str = Field(min_length=2, max_length=200)
    graduation_year: int = Field(ge=1950, le=2100)
    motivation_statement: str = Field(min_length=30, max_length=10000)


class ScholarshipApplicationReview(BaseModel):
    status: ApplicationStatus
    admin_notes: str | None = Field(default=None, max_length=10000)


def application_output(application: ScholarshipApplicationModel, scholarship: ScholarshipModel):
    return {
        "uuid": str(application.uuid),
        "scholarship_uuid": str(scholarship.uuid),
        "scholarship_title": scholarship.title,
        "student_id": application.student_id,
        "full_name": application.full_name,
        "email": application.email,
        "phone_number": application.phone_number,
        "education_level": application.education_level,
        "institution": application.institution,
        "field_of_study": application.field_of_study,
        "graduation_year": application.graduation_year,
        "motivation_statement": application.motivation_statement,
        "status": application.status,
        "admin_notes": application.admin_notes,
        "created_at": application.created_at,
        "updated_at": application.updated_at,
    }


async def require_student(user: User, db: AsyncSession):
    if user.id is None or not await SQLAlchemyRbacRepository(db).user_has_role(user.id, "student"):
        raise HTTPException(status_code=403, detail="STUDENT_ROLE_REQUIRED")


async def require_scholarship_admin(user: User, db: AsyncSession):
    if user.id is None:
        raise HTTPException(status_code=403, detail="ADMIN_ROLE_REQUIRED")
    rbac = SQLAlchemyRbacRepository(db)
    if user.is_superuser:
        return
    is_admin = await rbac.user_has_role(user.id, "admin")
    is_superadmin = await rbac.user_has_role(user.id, "superadmin")
    if not (is_admin or is_superadmin):
        raise HTTPException(status_code=403, detail="ADMIN_ROLE_REQUIRED")


@router.post("", status_code=201)
async def submit_scholarship_application(
    payload: ScholarshipApplicationCreate,
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_student(user, db)

    scholarship = await db.scalar(
        select(ScholarshipModel)
        .where(ScholarshipModel.uuid == payload.scholarship_uuid)
        .where(ScholarshipModel.is_published.is_(True))
        .where(ScholarshipModel.deleted_at.is_(None))
    )
    if scholarship is None:
        raise HTTPException(status_code=404, detail="Published scholarship not found.")

    if scholarship.deadline and scholarship.deadline < date.today():
        raise HTTPException(status_code=400, detail="APPLICATION_DEADLINE_PASSED")

    existing = await db.scalar(
        select(ScholarshipApplicationModel.id)
        .where(ScholarshipApplicationModel.scholarship_id == scholarship.id)
        .where(ScholarshipApplicationModel.student_id == user.id)
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="APPLICATION_ALREADY_SUBMITTED")

    application = ScholarshipApplicationModel(
        scholarship_id=scholarship.id,
        student_id=user.id,
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        phone_number=payload.phone_number.strip(),
        education_level=payload.education_level.strip(),
        institution=payload.institution.strip(),
        field_of_study=payload.field_of_study.strip(),
        graduation_year=payload.graduation_year,
        motivation_statement=payload.motivation_statement.strip(),
        status="submitted",
    )
    db.add(application)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="APPLICATION_ALREADY_SUBMITTED") from None

    await db.refresh(application)
    return application_output(application, scholarship)


@router.get("/me")
async def list_my_scholarship_applications(
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_student(user, db)
    result = await db.execute(
        select(ScholarshipApplicationModel, ScholarshipModel)
        .join(ScholarshipModel, ScholarshipModel.id == ScholarshipApplicationModel.scholarship_id)
        .where(ScholarshipApplicationModel.student_id == user.id)
        .where(ScholarshipApplicationModel.deleted_at.is_(None))
        .order_by(ScholarshipApplicationModel.created_at.desc())
    )
    return [
        application_output(application, scholarship)
        for application, scholarship in result.all()
    ]


@router.get("")
async def list_all_scholarship_applications(
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_scholarship_admin(user, db)
    result = await db.execute(
        select(ScholarshipApplicationModel, ScholarshipModel)
        .join(ScholarshipModel, ScholarshipModel.id == ScholarshipApplicationModel.scholarship_id)
        .where(ScholarshipApplicationModel.deleted_at.is_(None))
        .order_by(ScholarshipApplicationModel.created_at.desc())
    )
    return [
        application_output(application, scholarship)
        for application, scholarship in result.all()
    ]


@router.patch("/{application_uuid}")
async def review_scholarship_application(
    application_uuid: UUID,
    payload: ScholarshipApplicationReview,
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_scholarship_admin(user, db)
    result = await db.execute(
        select(ScholarshipApplicationModel, ScholarshipModel)
        .join(ScholarshipModel, ScholarshipModel.id == ScholarshipApplicationModel.scholarship_id)
        .where(ScholarshipApplicationModel.uuid == application_uuid)
        .where(ScholarshipApplicationModel.deleted_at.is_(None))
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=404, detail="Scholarship application not found.")

    application, scholarship = row
    application.status = payload.status
    application.admin_notes = payload.admin_notes.strip() if payload.admin_notes else None
    await db.commit()
    await db.refresh(application)
    return application_output(application, scholarship)
