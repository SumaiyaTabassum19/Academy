from datetime import date
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.email import send_email
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.auth.api.dependencies import require_authenticated_user
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.career.api.schemas import CareerApplicationReview, CareerApplicationInput
from app.modules.career.api.uploads import save_resume, career_resume_path
from app.modules.career.infrastructure.persistence.models import CareerApplicationModel, CareerJobModel

router = APIRouter(
    prefix="/career-applications",
    tags=["career-applications"],
    route_class=CleanRoute,
)

APPLICATION_STATUSES = {
    "received", "reviewing", "shortlisted", "interview", "selected", "rejected"
}


async def require_career_admin(user, db: AsyncSession):
    if user.id is None:
        raise HTTPException(403, "Admin access required.")
    if user.is_superuser:
        return
    rbac = SQLAlchemyRbacRepository(db)
    if not (
        await rbac.user_has_role(user.id, "admin")
        or await rbac.user_has_role(user.id, "superadmin")
    ):
        raise HTTPException(403, "Admin or superadmin role required.")


def serialize(application: CareerApplicationModel, job: CareerJobModel) -> dict:
    return {
        "uuid": str(application.uuid),
        "job_uuid": str(job.uuid),
        "job_title": job.title,
        "job_slug": job.slug,
        "full_name": application.full_name,
        "email": application.email,
        "phone": application.phone,
        "portfolio_url": application.portfolio_url,
        "cover_letter": application.cover_letter,
        "resume_filename": application.resume_filename,
        "resume_size_bytes": application.resume_size_bytes,
        "status": application.status,
        "admin_notes": application.admin_notes,
        "created_at": application.created_at,
        "updated_at": application.updated_at,
    }


@router.post("", status_code=201)
async def submit_application(
    job_slug: str = Form(..., min_length=2, max_length=250),
    full_name: str = Form(..., min_length=2, max_length=200),
    email: str = Form(..., min_length=5, max_length=320),
    phone: str = Form(..., min_length=5, max_length=40),
    portfolio_url: str | None = Form(default=None, max_length=1000),
    cover_letter: str = Form(..., min_length=10, max_length=5000),
    resume: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    payload = CareerApplicationInput(
        full_name=full_name,
        email=email,
        phone=phone,
        portfolio_url=portfolio_url,
        cover_letter=cover_letter,
    )

    job = await db.scalar(select(CareerJobModel).where(
        CareerJobModel.slug == job_slug,
        CareerJobModel.status == "published",
        CareerJobModel.deleted_at.is_(None),
    ))
    if job is None:
        raise HTTPException(404, "This job is not accepting applications.")

    if job.application_deadline and job.application_deadline < date.today():
        raise HTTPException(400, "The application deadline has passed.")

    saved = await save_resume(resume)
    application = CareerApplicationModel(
        job_id=job.id,
        full_name=payload.full_name,
        email=str(payload.email),
        phone=payload.phone,
        portfolio_url=payload.portfolio_url,
        cover_letter=payload.cover_letter,
        resume_storage_key=saved["storage_key"],
        resume_filename=saved["filename"],
        resume_content_type=saved["content_type"],
        resume_size_bytes=saved["size_bytes"],
        status="received",
    )
    db.add(application)

    try:
        await db.commit()
        await db.refresh(application)
    except Exception:
        await db.rollback()
        saved["path"].unlink(missing_ok=True)
        raise

    recipients = await db.scalars(
        select(UserModel.email).where(
            UserModel.is_superuser.is_(True),
            UserModel.status == "active",
        )
    )
    subject = f"New Career Application | {job.title}"
    body = (
        f"A new career application has been received.\n\n"
        f"Position: {job.title}\n"
        f"Applicant: {application.full_name}\n"
        f"Email: {application.email}\n"
        f"Phone: {application.phone}\n"
        f"Application ID: {application.uuid}\n"
    )
    for recipient in set(recipients.all()):
        if recipient:
            try:
                await send_email(recipient, subject, body)
            except Exception:
                pass

    return SuccessEnvelope(statusCode=201, data={
        "uuid": str(application.uuid),
        "status": application.status,
        "message": "Your application has been submitted successfully.",
    })


@router.get("")
async def list_applications(
    status: str | None = None,
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user=Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_career_admin(user, db)

    query = (
        select(CareerApplicationModel, CareerJobModel)
        .join(CareerJobModel, CareerJobModel.id == CareerApplicationModel.job_id)
        .where(CareerApplicationModel.deleted_at.is_(None))
    )
    if status:
        if status not in APPLICATION_STATUSES:
            raise HTTPException(422, "Invalid application status.")
        query = query.where(CareerApplicationModel.status == status)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(
            CareerApplicationModel.full_name.ilike(term)
            | CareerApplicationModel.email.ilike(term)
            | CareerJobModel.title.ilike(term)
        )

    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    result = await db.execute(
        query.order_by(CareerApplicationModel.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return SuccessEnvelope(statusCode=200, data={
        "items": [serialize(application, job) for application, job in result.all()],
        "total": total or 0,
        "offset": offset,
        "limit": limit,
    })


@router.get("/{application_uuid}")
async def read_application(
    application_uuid: UUID,
    user=Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_career_admin(user, db)
    result = await db.execute(
        select(CareerApplicationModel, CareerJobModel)
        .join(CareerJobModel, CareerJobModel.id == CareerApplicationModel.job_id)
        .where(CareerApplicationModel.uuid == application_uuid)
        .where(CareerApplicationModel.deleted_at.is_(None))
    )
    row = result.first()
    if row is None:
        raise HTTPException(404, "Application not found.")
    return SuccessEnvelope(statusCode=200, data=serialize(*row))


@router.patch("/{application_uuid}")
async def review_application(
    application_uuid: UUID,
    payload: CareerApplicationReview,
    user=Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_career_admin(user, db)
    if payload.status not in APPLICATION_STATUSES:
        raise HTTPException(422, "Invalid application status.")

    result = await db.execute(
        select(CareerApplicationModel, CareerJobModel)
        .join(CareerJobModel, CareerJobModel.id == CareerApplicationModel.job_id)
        .where(CareerApplicationModel.uuid == application_uuid)
        .where(CareerApplicationModel.deleted_at.is_(None))
    )
    row = result.first()
    if row is None:
        raise HTTPException(404, "Application not found.")

    application, job = row
    application.status = payload.status
    application.admin_notes = payload.admin_notes.strip() if payload.admin_notes else None
    await db.commit()
    await db.refresh(application)
    return SuccessEnvelope(statusCode=200, data=serialize(application, job))


@router.get("/{application_uuid}/resume")
async def download_resume(
    application_uuid: UUID,
    user=Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    await require_career_admin(user, db)
    application = await db.scalar(
        select(CareerApplicationModel).where(
            CareerApplicationModel.uuid == application_uuid,
            CareerApplicationModel.deleted_at.is_(None),
        )
    )
    if application is None:
        raise HTTPException(404, "Application not found.")

    path = career_resume_path(application.resume_storage_key)
    return FileResponse(
        path,
        media_type=application.resume_content_type,
        filename=Path(application.resume_filename).name,
        content_disposition_type="attachment",
    )