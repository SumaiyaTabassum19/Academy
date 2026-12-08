import html
import logging
import re
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_authenticated_user
from app.core.database import get_db
from app.core.email import send_email
from app.modules.course.infrastructure.persistence.models import CourseModel
from app.modules.course.infrastructure.persistence.question_model import CourseQuestionModel
from app.modules.course.infrastructure.persistence.reply_model import CourseQuestionReplyModel
from app.modules.rbac.infrastructure.persistence.repository import SQLAlchemyRbacRepository
from app.modules.user.domain.entities import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/course-questions", tags=["course-questions"])

STAFF_ROLES = ("superadmin", "admin", "instructor", "teaching_assistant")


class QuestionCreate(BaseModel):
    course_uuid: UUID
    name: str = Field(min_length=2, max_length=200)
    email: str = Field(min_length=5, max_length=320)
    message: str = Field(min_length=5, max_length=5000)


class QuestionStatusUpdate(BaseModel):
    status: str = Field(pattern="^(new|in_progress|answered)$")


class QuestionReplyCreate(BaseModel):
    message: str = Field(min_length=2, max_length=5000)


class QuestionOutput(BaseModel):
    uuid: str
    course_uuid: str
    course_name: str
    name: str
    email: str
    message: str
    status: str
    created_at: datetime


class QuestionReplyOutput(BaseModel):
    uuid: str
    question_uuid: str
    staff_user_id: int | None
    staff_name: str
    message: str
    email_status: str
    email_error: str | None
    sent_at: datetime | None
    created_at: datetime


async def require_course_question_staff(
    user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    if user.id is None:
        raise HTTPException(status_code=403, detail="Staff access required.")

    repo = SQLAlchemyRbacRepository(db)
    for role in STAFF_ROLES:
        if await repo.user_has_role(user.id, role):
            return user

    raise HTTPException(status_code=403, detail="COURSE_QUESTION_STAFF_REQUIRED")


def _staff_display_name(user: User) -> str:
    first = (getattr(user, "first_name", None) or "").strip()
    last = (getattr(user, "last_name", None) or "").strip()
    return " ".join(part for part in (first, last) if part) or getattr(user, "username", None) or "MTNS Academy Staff"


def _reply_output(reply: CourseQuestionReplyModel, question: CourseQuestionModel) -> QuestionReplyOutput:
    return QuestionReplyOutput(
        uuid=str(reply.uuid),
        question_uuid=str(question.uuid),
        staff_user_id=reply.staff_user_id,
        staff_name=reply.staff_name,
        message=reply.message,
        email_status=reply.email_status,
        email_error=reply.email_error,
        sent_at=reply.sent_at,
        created_at=reply.created_at,
    )


async def _deliver_reply(
    reply: CourseQuestionReplyModel,
    question: CourseQuestionModel,
    course: CourseModel,
) -> None:
    subject = f"Re: Your question about {course.name} | MTNS Academy"
    plain_body = (
        f"Hello {question.name},\n\n"
        "Thank you for contacting MTNS Academy.\n\n"
        f"Your question:\n{question.message}\n\n"
        f"Our reply from {reply.staff_name}:\n{reply.message}\n\n"
        "Regards,\nMTNS Academy"
    )
    html_body = (
        f"<p>Hello {html.escape(question.name)},</p>"
        "<p>Thank you for contacting MTNS Academy.</p>"
        f"<p><strong>Your question:</strong><br>{html.escape(question.message).replace(chr(10), '<br>')}</p>"
        f"<p><strong>Our reply from {html.escape(reply.staff_name)}:</strong><br>{html.escape(reply.message).replace(chr(10), '<br>')}</p>"
        "<p>Regards,<br>MTNS Academy</p>"
    )

    try:
        sent = await send_email(question.email, subject, plain_body, html_body)
        if sent:
            reply.email_status = "sent"
            reply.email_error = None
            reply.sent_at = datetime.now(timezone.utc)
        else:
            reply.email_status = "failed"
            reply.email_error = "SMTP is not configured or the email service did not send the message."
    except Exception as exc:
        logger.exception("Course question reply email failed: %s", reply.uuid)
        reply.email_status = "failed"
        reply.email_error = str(exc)[:4000]


async def _get_question_and_course(
    question_uuid: UUID,
    db: AsyncSession,
) -> tuple[CourseQuestionModel, CourseModel]:
    result = await db.execute(
        select(CourseQuestionModel, CourseModel)
        .join(CourseModel, CourseModel.id == CourseQuestionModel.course_id)
        .where(CourseQuestionModel.uuid == question_uuid)
        .where(CourseQuestionModel.deleted_at.is_(None))
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=404, detail="Course question not found.")
    return row[0], row[1]


@router.post("", status_code=201)
async def submit_course_question(
    payload: QuestionCreate,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    course = await db.scalar(
        select(CourseModel)
        .where(CourseModel.uuid == payload.course_uuid)
        .where(CourseModel.status == "published")
        .where(CourseModel.deleted_at.is_(None))
    )
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found.")

    question = CourseQuestionModel(
        course_id=course.id,
        name=payload.name.strip(),
        email=email,
        message=payload.message.strip(),
        status="new",
    )
    db.add(question)
    await db.commit()
    await db.refresh(question)

    return {
        "message": "Your question has been submitted successfully.",
        "uuid": str(question.uuid),
        "status": question.status,
    }


@router.get("", response_model=list[QuestionOutput])
async def list_course_questions(
    status: str | None = Query(default=None, pattern="^(new|in_progress|answered)$"),
    course_uuid: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(require_course_question_staff),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(CourseQuestionModel, CourseModel)
        .join(CourseModel, CourseModel.id == CourseQuestionModel.course_id)
        .where(CourseQuestionModel.deleted_at.is_(None))
        .order_by(CourseQuestionModel.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if status:
        stmt = stmt.where(CourseQuestionModel.status == status)
    if course_uuid:
        stmt = stmt.where(CourseModel.uuid == course_uuid)

    result = await db.execute(stmt)
    rows = result.unique().all()
    return [
        QuestionOutput(
            uuid=str(question.uuid),
            course_uuid=str(course.uuid),
            course_name=course.name,
            name=question.name,
            email=question.email,
            message=question.message,
            status=question.status,
            created_at=question.created_at,
        )
        for question, course in rows
    ]


@router.patch("/{question_uuid}/status")
async def update_course_question_status(
    question_uuid: UUID,
    payload: QuestionStatusUpdate,
    user: User = Depends(require_course_question_staff),
    db: AsyncSession = Depends(get_db),
):
    question = await db.scalar(
        select(CourseQuestionModel)
        .where(CourseQuestionModel.uuid == question_uuid)
        .where(CourseQuestionModel.deleted_at.is_(None))
    )
    if question is None:
        raise HTTPException(status_code=404, detail="Course question not found.")

    question.status = payload.status
    await db.commit()
    return {"uuid": str(question.uuid), "status": question.status}


@router.get("/{question_uuid}/replies", response_model=list[QuestionReplyOutput])
async def list_course_question_replies(
    question_uuid: UUID,
    user: User = Depends(require_course_question_staff),
    db: AsyncSession = Depends(get_db),
):
    question, _course = await _get_question_and_course(question_uuid, db)
    result = await db.execute(
        select(CourseQuestionReplyModel)
        .where(CourseQuestionReplyModel.question_id == question.id)
        .where(CourseQuestionReplyModel.deleted_at.is_(None))
        .order_by(CourseQuestionReplyModel.created_at.asc())
    )
    return [
        _reply_output(reply, question)
        for reply in result.scalars().all()
    ]


@router.post("/{question_uuid}/replies", response_model=QuestionReplyOutput, status_code=201)
async def create_course_question_reply(
    question_uuid: UUID,
    payload: QuestionReplyCreate,
    user: User = Depends(require_course_question_staff),
    db: AsyncSession = Depends(get_db),
):
    question, course = await _get_question_and_course(question_uuid, db)
    reply = CourseQuestionReplyModel(
        question_id=question.id,
        staff_user_id=user.id,
        staff_name=_staff_display_name(user),
        message=payload.message.strip(),
        email_status="pending",
    )
    db.add(reply)
    await db.commit()
    await db.refresh(reply)

    await _deliver_reply(reply, question, course)
    await db.commit()
    await db.refresh(reply)
    return _reply_output(reply, question)


@router.post("/replies/{reply_uuid}/retry", response_model=QuestionReplyOutput)
async def retry_course_question_reply_email(
    reply_uuid: UUID,
    user: User = Depends(require_course_question_staff),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CourseQuestionReplyModel, CourseQuestionModel, CourseModel)
        .join(CourseQuestionModel, CourseQuestionModel.id == CourseQuestionReplyModel.question_id)
        .join(CourseModel, CourseModel.id == CourseQuestionModel.course_id)
        .where(CourseQuestionReplyModel.uuid == reply_uuid)
        .where(CourseQuestionReplyModel.deleted_at.is_(None))
        .where(CourseQuestionModel.deleted_at.is_(None))
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=404, detail="Course question reply not found.")

    reply, question, course = row
    if reply.email_status == "sent":
        raise HTTPException(status_code=409, detail="This reply email has already been sent.")
    if reply.email_status not in ("pending", "failed"):
        raise HTTPException(status_code=409, detail="This reply cannot be retried.")

    reply.email_status = "pending"
    reply.email_error = None
    await db.commit()

    await _deliver_reply(reply, question, course)
    await db.commit()
    await db.refresh(reply)
    return _reply_output(reply, question)
