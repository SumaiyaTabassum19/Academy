from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.email import send_email
from app.modules.user.infrastructure.persistence.models import UserModel

router = APIRouter(prefix="/contact", tags=["Contact"])


class ContactMessageRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    message: str = Field(min_length=5, max_length=5000)

    @field_validator("name", "message")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


@router.post("/messages")
async def submit_contact_message(
    payload: ContactMessageRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    recipients = (
        await db.scalars(
            select(UserModel.email)
            .where(
                UserModel.is_superuser.is_(True),
                UserModel.status == "active",
            )
            .order_by(UserModel.id.asc())
        )
    ).all()

    recipients = list(dict.fromkeys(
        email.strip().lower()
        for email in recipients
        if email and email.strip()
    ))

    if not recipients:
        raise HTTPException(
            status_code=503,
            detail="Contact service is temporarily unavailable.",
        )

    subject = f"MTNS Academy | Website Contact Message from {payload.name}"
    body_text = (
        "A new message was submitted through the MTNS Academy website contact form.\n\n"
        f"Name: {payload.name}\n"
        f"Email: {payload.email}\n\n"
        "Message:\n"
        f"{payload.message}\n"
    )

    delivered = False
    for recipient in recipients:
        try:
            if await send_email(recipient, subject, body_text):
                delivered = True
        except Exception:
            # Do not expose provider errors or message content to the visitor.
            continue

    if not delivered:
        raise HTTPException(
            status_code=503,
            detail="Your message could not be delivered. Please try again later.",
        )

    return {"message": "Your message has been sent successfully."}