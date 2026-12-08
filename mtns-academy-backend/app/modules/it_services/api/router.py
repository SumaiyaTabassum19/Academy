from datetime import UTC, datetime, time as dt_time, timedelta
from typing import Literal
import hashlib
import secrets
from decimal import Decimal
from app.modules.payment.infrastructure.persistence.models import PaymentModel, RefundModel
from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceProjectModel,
    ITServiceMilestoneModel,
)
from app.modules.it_services.infrastructure.persistence.quotation_models import (
    ITServicePaymentModel,
)
from uuid import UUID

import os
from sqlalchemy import text
from app.core.email import send_email
from app.modules.service_request_email import render_verification_email
from fastapi import APIRouter, Depends, HTTPException, Query, Form, File, UploadFile
from pydantic import BaseModel, EmailStr, Field, field_validator
from fastapi.responses import FileResponse
from app.modules.service_request_attachments import save_attachments, attachment_path
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import has_permission, require_authenticated_user, require_permission
from datetime import datetime, timezone
from app.modules.notification.domain.entities import Notification, NotificationChannel
from app.modules.notification.domain.sender import Recipient
from app.modules.notification.infrastructure.senders.registry import get_sender
from app.modules.user.domain.entities import User
from app.core.database import get_db
from app.core.ratelimit import rate_limit, rate_limit_by_user
from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
)
from app.modules.it_services.infrastructure.persistence.quotation_models import (
    ITServiceQuotationModel,
    ITServiceTrackingTokenModel,
    ITServicePaymentModel,
)

router = APIRouter(tags=["IT Services"])

async def _deliver_service_confirmation(user: User, request_uuid: UUID, service_label: str) -> str | None:
    """Return a channel only after a real provider delivery receipt."""
    from app.modules.notification.domain.entities import Notification, NotificationChannel
    from app.modules.notification.domain.sender import Recipient
    from app.modules.notification.infrastructure.senders.registry import get_sender

    display_name = " ".join(
        part for part in (user.first_name, user.last_name) if part
    ).strip() or user.username

    title = f"MTNS Academy - {service_label} Service Request Received ({str(request_uuid)[:8]})"
    body = (
        f"Hello {display_name},\n\n"
        f"We have received your {service_label} service request. "
        "Our team will review it and contact you with the next steps.\n\n"
        f"Request reference: {request_uuid}\n\nMTNS Academy"
    )

    recipient = Recipient(
        user_id=int(user.id or 0),
        email=user.email.value if user.email else None,
        phone=user.phone_number.value if user.phone_number else None,
        whatsapp_opt_in=bool(
            user.whatsapp_opt_in and user.phone_number_verified is True
        ),
        name=display_name,
    )

    for channel in (NotificationChannel.EMAIL, NotificationChannel.WHATSAPP):
        notification = Notification(
            recipient_id=int(user.id or 0),
            channel=channel,
            type=f"{service_label.lower().replace('&', 'and')}.request_received",
            title=title,
            body=body,
        )
        try:
            result = await get_sender(channel).send(notification, recipient)
        except Exception:
            continue

        # DeliveryResult.skipped() currently has delivered=True.
        # Never treat a skipped channel as successful delivery.
        if result.delivered and not (result.detail or "").lower().startswith("skipped:"):
            return channel.value

    return None
SERVICE_SLUGS = {
    "website-development",
    "web-application-development",
    "ecommerce-development",
    "backend-api-development",
    "educational-software-lms",
    "ui-ux-design",
    "graphic-design-branding",
    "hosting-deployment-maintenance",
    "it-support-security",
    "seo-digital-solutions",
}

BUDGETS = {
    "Below à§³10,000",
    "à§³10,000-à§³30,000",
    "à§³30,000 - à§³60,000",
    "à§³60,000-à§³100,000",
    "Above à§³100,000",
    "Not decided",
}
TIMELINES = {"2 weeks", "1 month", "2-3 months", "Flexible"}
STATUSES = {
    "received",
    "reviewing",
    "contacted",
    "quoted",
    "in_progress",
    "completed",
    "rejected",
}
TRANSITIONS = {
    "received": {"reviewing", "rejected"},
    "reviewing": {"contacted", "quoted", "rejected"},
    "contacted": {"quoted", "rejected"},
    "quoted": {"in_progress", "rejected"},
    "in_progress": {"completed"},
    "completed": set(),
    "rejected": set(),
}


class CreateITServiceRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    service: str
    project_title: str | None = Field(default=None, max_length=200)
    details: str = Field(min_length=10, max_length=10000)
    budget: str | None = None
    timeline: str | None = None

    @field_validator("service")
    @classmethod
    def validate_service(cls, value: str) -> str:
        if value not in SERVICE_SLUGS:
            raise ValueError("Invalid IT service")
        return value

    @field_validator("budget")
    @classmethod
    def validate_budget(cls, value: str | None) -> str | None:
        if value is not None and value not in BUDGETS:
            raise ValueError("Invalid budget option")
        return value

    @field_validator("timeline")
    @classmethod
    def validate_timeline(cls, value: str | None) -> str | None:
        if value is not None and value not in TIMELINES:
            raise ValueError("Invalid timeline option")
        return value


class UpdateRequestStatus(BaseModel):
    status: Literal[
        "received",
        "reviewing",
        "contacted",
        "quoted",
        "in_progress",
        "completed",
        "rejected",
    ]
    admin_note: str | None = Field(default=None, max_length=5000)


def serialize_request(item: ITServiceRequestModel, include_admin_fields: bool = False) -> dict:
    return {
        "uuid": str(item.uuid),
        "name": item.name,
        "email": item.email,
        "phone": item.phone,
        "service": item.service_slug,
        "project_title": item.project_title,
        "details": item.details,
        "budget": item.budget,
        "timeline": item.timeline,
        "attachments": [
            {k: v for k, v in file.items() if k != "storage_key"}
            | {"download_url": f"/api/v1/it-services/requests/{item.uuid}/attachments/{file[chr(117)+chr(117)+chr(105)+chr(100)]}"}
            for file in (item.attachments or [])
        ],
        "status": item.status,
        "confirmation_sent": item.confirmation_sent_at is not None,
        "confirmation_sent_at": item.confirmation_sent_at,
        "confirmation_channel": item.confirmation_channel,
        "verification_email_sent": item.verification_email_sent_at is not None,
        "verification_email_sent_at": item.verification_email_sent_at,
        "verification_email_channel": item.verification_email_channel,
        "communication_history": item.communication_history or [],
        **({"admin_note": item.admin_note} if include_admin_fields else {}),
        "created_at": item.created_at,
        "updated_at": item.updated_at,
        "status_changed_at": item.status_changed_at,
    }



async def _send_request_verification_email(
    request_item,
    db: AsyncSession,
) -> bool:
    """Send a non-blocking receipt email after a service request is saved."""
    recipient_email = (request_item.email or "").strip().lower()
    service_name = (request_item.service_slug or "").replace("-", " ").title()
    reference = str(request_item.uuid)
    subject = (
        f"MTNS Academy | {service_name} Request Received ({reference[:8]})"
    )

    delivered = False
    attempted_at = datetime.now(UTC)

    if recipient_email:
        public_url = (
            os.getenv("PUBLIC_WEB_URL")
            or os.getenv("NEXT_PUBLIC_SITE_URL")
            or "http://localhost:3000"
        )

        body_text, body_html = render_verification_email(
            recipient_name=request_item.name,
            service_name=service_name,
            request_reference=reference,
            submitted_at=(
                request_item.created_at.isoformat()
                if request_item.created_at
                else attempted_at.isoformat()
            ),
            website_url=public_url,
        )

        try:
            delivered = bool(
                await send_email(
                    recipient_email,
                    subject,
                    body_text,
                    body_html=body_html,
                )
            )
        except Exception:
            # Email failure must not discard the already-created request.
            delivered = False

    if delivered:
        request_item.verification_email_sent_at = datetime.now(UTC)
        request_item.verification_email_channel = "email"

    history = list(request_item.communication_history or [])
    history.append({
        "type": "verification_email",
        "channel": "email",
        "recipient": recipient_email or None,
        "subject": subject,
        "status": "delivered" if delivered else "failed",
        "sent_at": (
            request_item.verification_email_sent_at.isoformat()
            if delivered
            else attempted_at.isoformat()
        ),
    })
    request_item.communication_history = history

    await db.flush()
    return delivered
async def _create_it_service_request_record(payload, current_user, db):
    display_name = " ".join(
        part for part in (current_user.first_name, current_user.last_name) if part
    ).strip() or current_user.username

    item = ITServiceRequestModel(
        user_id=current_user.id,
        name=display_name[:160],
        email=current_user.email.value.lower(),
        phone=current_user.phone_number.value if current_user.phone_number else None,
        service_slug=payload.service,
        project_title=payload.project_title,
        details=payload.details.strip(),
        budget=payload.budget,
        timeline=payload.timeline,
        status="received",
    )
    db.add(item)
    await db.flush()
    await db.refresh(item)
    return item

@router.post(
    "/public/it-services/requests",
    status_code=201,
    dependencies=[
        Depends(
            rate_limit_by_user(
                limit=5,
                window_seconds=3600,
                scope="public:it-services:request",
            )
        )
    ],
)
async def create_public_request(
    payload: CreateITServiceRequest,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    item = await _create_it_service_request_record(payload, current_user, db)
    await _send_request_verification_email(item, db)
    return {"statusCode": 201, "data": serialize_request(item)}


@router.post(
    "/public/it-services/requests/with-attachments",
    status_code=201,
    dependencies=[Depends(rate_limit_by_user(limit=5, window_seconds=3600, scope="public:it-services:request"))],
)
async def create_public_request_with_attachments(
    name: str = Form(...),
    email: str = Form(...),
    phone: str | None = Form(default=None),
    service: str = Form(...),
    project_title: str | None = Form(default=None),
    details: str = Form(...),
    budget: str | None = Form(default=None),
    timeline: str | None = Form(default=None),
    attachments: list[UploadFile] | None = File(default=None),
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    payload = CreateITServiceRequest(
        name=name, email=email, phone=phone, service=service,
        project_title=project_title, details=details, budget=budget, timeline=timeline,
    )
    item = await _create_it_service_request_record(payload, current_user, db)
    item.attachments = await save_attachments(attachments, "it")
    await db.flush()
    await db.refresh(item)
    await _send_request_verification_email(item, db)
    await db.flush()
    await db.refresh(item)
    return {"statusCode": 201, "data": serialize_request(item)}


@router.get(
    "/it-services/requests/{request_uuid}/attachments/{attachment_uuid}",
    dependencies=[Depends(require_permission("it_service_request:read"))],
)
async def download_it_service_request_attachment(
    request_uuid: UUID, attachment_uuid: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    can_manage: bool = Depends(has_permission("it_service_request:update")),
):
    item = await db.scalar(select(ITServiceRequestModel).where(ITServiceRequestModel.uuid == request_uuid))
    if item is None or (not can_manage and item.user_id != current_user.id):
        raise HTTPException(404, "IT service request not found.")
    file = next((f for f in (item.attachments or []) if f.get("uuid") == str(attachment_uuid)), None)
    if file is None:
        raise HTTPException(404, "Attachment not found.")
    return FileResponse(
        attachment_path(file["storage_key"]),
        media_type=file["mime_type"],
        filename=file["original_filename"],
        content_disposition_type="attachment",
    )



async def _student_service_payment_summary(
    db: AsyncSession,
    request_item,
    quotation_model,
    service_payment_model,
    payment_target_column: str,
) -> str:
    offer_mode = next(
        (
            entry.get("offer_mode")
            for entry in reversed(request_item.communication_history or [])
            if isinstance(entry, dict)
            and entry.get("type") == "service_offer_email"
            and entry.get("offer_mode")
        ),
        None,
    )

    if offer_mode == "free_service":
        return "Paid"

    quotation = await db.scalar(
        select(quotation_model)
        .where(quotation_model.request_id == request_item.id)
        .order_by(quotation_model.version.desc())
        .limit(1)
    )

    if offer_mode == "quotation":
        if quotation is None:
            return "Unpaid"
        return f"Remaining: ৳{quotation.final_amount:,.2f}"

    if offer_mode != "direct_payment" or quotation is None:
        return "Unpaid"

    service_payment_ids = select(service_payment_model.id).where(
        service_payment_model.quotation_id == quotation.id
    )
    target_column = getattr(PaymentModel, payment_target_column)

    payments = (
        await db.scalars(
            select(PaymentModel).where(
                target_column.in_(service_payment_ids),
                PaymentModel.status.in_(("succeeded", "partially_refunded")),
            )
        )
    ).all()

    net_paid = 0
    for payment in payments:
        refunded = await db.scalar(
            select(func.coalesce(func.sum(RefundModel.amount), 0)).where(
                RefundModel.payment_id == payment.id,
                RefundModel.status == "succeeded",
            )
        )
        net_paid += max(0, payment.amount - (refunded or 0))

    return "Paid" if net_paid >= quotation.total_amount else "Unpaid"

@router.get(
    "/it-services/requests",
    dependencies=[Depends(require_permission("it_service_request:list"))],
)
async def list_requests(
    status: str | None = Query(default=None),
    service: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    can_manage: bool = Depends(has_permission("it_service_request:update")),
):
    if status is not None and status not in STATUSES:
        raise HTTPException(422, "Invalid request status")
    if service is not None and service not in SERVICE_SLUGS:
        raise HTTPException(422, "Invalid service")

    filters = []
    if not can_manage:
        filters.append(ITServiceRequestModel.user_id == current_user.id)
    if status:
        filters.append(ITServiceRequestModel.status == status)
    if service:
        filters.append(ITServiceRequestModel.service_slug == service)
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                ITServiceRequestModel.name.ilike(term),
                ITServiceRequestModel.email.ilike(term),
                ITServiceRequestModel.project_title.ilike(term),
                ITServiceRequestModel.details.ilike(term),
            )
        )

    total = await db.scalar(
        select(func.count()).select_from(ITServiceRequestModel).where(*filters)
    )
    result = await db.scalars(
        select(ITServiceRequestModel)
        .where(*filters)
        .order_by(ITServiceRequestModel.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    rows = result.all()
    serialized_items = []

    for item in rows:
        serialized = serialize_request(item, include_admin_fields=can_manage)

        if not can_manage:
            serialized["payment_summary"] = await _student_service_payment_summary(
                db,
                item,
                ITServiceQuotationModel,
                ITServicePaymentModel,
                "it_service_payment_id",
            )

        serialized_items.append(serialized)

    return {
        "statusCode": 200,
        "data": {
            "items": serialized_items,
            "total": total or 0,
            "offset": offset,
            "limit": limit,
        },
    }


@router.get(
    "/it-services/requests/{request_uuid}",
    dependencies=[Depends(require_permission("it_service_request:read"))],
)
async def get_request(
    request_uuid: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    can_manage: bool = Depends(has_permission("it_service_request:update")),
):
    item = await db.scalar(
        select(ITServiceRequestModel).where(ITServiceRequestModel.uuid == request_uuid)
    )
    if item is None or (not can_manage and item.user_id != current_user.id):
        raise HTTPException(404, "IT service request not found")
    return {"statusCode": 200, "data": serialize_request(item, include_admin_fields=can_manage)}


@router.patch(
    "/it-services/requests/{request_uuid}/status",
    dependencies=[Depends(require_permission("it_service_request:update"))],
)
async def update_request_status(
    request_uuid: UUID,
    payload: UpdateRequestStatus,
    db: AsyncSession = Depends(get_db),
):
    item = await db.scalar(
        select(ITServiceRequestModel).where(ITServiceRequestModel.uuid == request_uuid)
    )
    if item is None:
        raise HTTPException(404, "IT service request not found")


    if payload.status != item.status:
        item.status = payload.status
        item.status_changed_at = datetime.now(UTC)

    if payload.admin_note is not None:
        item.admin_note = payload.admin_note

    await db.flush()
    await db.refresh(item)
    return {"statusCode": 200, "data": serialize_request(item)}




@router.post(
    "/it-services/requests/{request_uuid}/verification-email",
    dependencies=[Depends(require_permission("it_service_request:update"))],
)
async def send_service_verification_email(
    request_uuid: UUID,
    db: AsyncSession = Depends(get_db),
):
    request_item = await db.scalar(
        select(ITServiceRequestModel)
        .where(ITServiceRequestModel.uuid == request_uuid)
        .with_for_update()
    )
    if request_item is None:
        raise HTTPException(404, "IT Service request not found.")

    if not getattr(request_item, "user_id", None):
        raise HTTPException(409, "This request is not linked to a registered user.")

    recipient_email = (request_item.email or "").strip()
    if not recipient_email:
        raise HTTPException(409, "The registered user's email address is unavailable.")

    service_name = (request_item.service_slug or "").replace("-", " ").title()
    reference = str(request_item.uuid)
    public_url = os.getenv("PUBLIC_WEB_URL") or os.getenv("NEXT_PUBLIC_SITE_URL") or "http://localhost:3000"

    body_text, body_html = render_verification_email(
        recipient_name=request_item.name,
        service_name=service_name,
        request_reference=reference,
        submitted_at=request_item.created_at.isoformat() if request_item.created_at else datetime.now(UTC).isoformat(),
        website_url=public_url,
    )

    try:
        delivered = await send_email(
            recipient_email,
            f"MTNS Academy | {service_name} Request Received ({reference[:8]})",
            body_text,
            body_html=body_html,
        )
    except Exception as exc:
        raise HTTPException(503, "Verification email delivery failed.") from exc

    if not delivered:
        raise HTTPException(503, "Email provider did not confirm delivery.")

    sent_at = datetime.now(UTC)
    request_item.verification_email_sent_at = sent_at
    request_item.verification_email_channel = "email"
    history = list(request_item.communication_history or [])
    history.append({
        "type": "verification_email",
        "channel": "email",
        "recipient": recipient_email,
        "subject": f"MTNS Academy | {service_name} Request Received",
        "status": "delivered",
        "sent_at": sent_at.isoformat(),
    })
    request_item.communication_history = history

    await db.flush()
    return {
        "statusCode": 200,
        "data": {
            "verification_email_sent": True,
            "verification_email_sent_at": sent_at.isoformat(),
            "verification_email_channel": "email",
            "recipient": recipient_email,
        },
    }


# IT_SERVICE_QUOTATION_FLOW_V1
class CreateITServiceQuotation(BaseModel):
    total_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    advance_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    offer_mode: str = "quotation"
    validity_date: datetime | None = None
    terms: str | None = Field(default=None, max_length=10000)


def serialize_quotation(item: ITServiceQuotationModel) -> dict:
    return {
        "uuid": str(item.uuid),
        "version": item.version,
        "total_amount": str(item.total_amount),
        "advance_amount": str(item.advance_amount),
        "final_amount": str(item.final_amount),
        "currency": item.currency,
        "validity_date": item.validity_date.isoformat() if item.validity_date else None,
        "terms": item.terms,
        "status": item.status,
        "accepted_at": item.accepted_at.isoformat() if item.accepted_at else None,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def _get_valid_tracking_context(token: str, db: AsyncSession):
    if len(token) < 20 or len(token) > 256:
        raise HTTPException(404, "Tracking link is invalid or expired.")

    tracking = await db.scalar(
        select(ITServiceTrackingTokenModel).where(
            ITServiceTrackingTokenModel.token_hash == _token_digest(token),
            ITServiceTrackingTokenModel.revoked_at.is_(None),
        )
    )
    now = datetime.now(UTC)
    if (
        tracking is None
        or (tracking.expires_at is not None and tracking.expires_at <= now)
    ):
        raise HTTPException(404, "Tracking link is invalid or expired.")

    request_item = await db.get(ITServiceRequestModel, tracking.request_id)
    if request_item is None:
        raise HTTPException(404, "Request not found.")

    tracking.last_accessed_at = now
    return tracking, request_item


@router.get(
    "/it-services/requests/{request_uuid}/quotations",
    dependencies=[Depends(require_permission("it_service_request:read"))],
)
async def list_it_service_quotations(
    request_uuid: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    can_manage: bool = Depends(has_permission("it_service_request:update")),
):
    request_item = await db.scalar(
        select(ITServiceRequestModel).where(
            ITServiceRequestModel.uuid == request_uuid
        )
    )
    if request_item is None or (not can_manage and request_item.user_id != current_user.id):
        raise HTTPException(404, "IT service request not found.")

    rows = (
        await db.scalars(
            select(ITServiceQuotationModel)
            .where(ITServiceQuotationModel.request_id == request_item.id)
            .order_by(ITServiceQuotationModel.version.desc())
        )
    ).all()

    return {
        "statusCode": 200,
        "data": [serialize_quotation(row) for row in rows],
    }


@router.post(
    "/it-services/requests/{request_uuid}/quotations",
    status_code=201,
)
async def create_it_service_quotation(
    request_uuid: UUID,
    payload: CreateITServiceQuotation,
    user=Depends(require_permission("it_service_request:update")),
    db: AsyncSession = Depends(get_db),
):
    request_item = await db.scalar(
        select(ITServiceRequestModel)
        .where(ITServiceRequestModel.uuid == request_uuid)
        .with_for_update()
    )
    if request_item is None:
        raise HTTPException(404, "IT service request not found.")

    if request_item.status not in {"reviewing", "contacted", "quoted"}:
        raise HTTPException(
            409,
            "A quotation can only be issued while the request is reviewing, contacted, or quoted.",
        )

    if payload.offer_mode not in {"quotation", "direct_payment", "free_service"}:
        raise HTTPException(422, "offer_mode must be quotation, direct_payment, or free_service.")

    if payload.offer_mode == "free_service" and request_item.user_id is None:
        raise HTTPException(409, "Free Service is available only for registered users.")

    if payload.offer_mode == "free_service":
        total = Decimal("0.00")
        advance = Decimal("0.00")
    else:
        total = payload.total_amount.quantize(Decimal("0.01"))
        advance = payload.advance_amount.quantize(Decimal("0.01"))
        if total <= 0 or advance <= 0:
            raise HTTPException(422, "Paid offers require positive total and advance amounts.")
    if advance > total:
        raise HTTPException(422, "Advance amount cannot exceed total amount.")

    validity = payload.validity_date
    if validity is not None:
        if validity.tzinfo is None:
            validity = validity.replace(tzinfo=UTC)
        if validity <= datetime.now(UTC):
            raise HTTPException(422, "Quotation validity must be in the future.")

    latest_version = await db.scalar(
        select(func.max(ITServiceQuotationModel.version)).where(
            ITServiceQuotationModel.request_id == request_item.id
        )
    )
    version = (latest_version or 0) + 1

    # Previous sent quotations are cancelled when a new version is issued.
    previous = (
        await db.scalars(
            select(ITServiceQuotationModel).where(
                ITServiceQuotationModel.request_id == request_item.id,
                ITServiceQuotationModel.status == "sent",
            )
        )
    ).all()
    for old in previous:
        old.status = "cancelled"

    quote = ITServiceQuotationModel(
        request_id=request_item.id,
        version=version,
        total_amount=total,
        advance_amount=advance,
        final_amount=total - advance,
        currency="BDT",
        validity_date=validity,
        terms=payload.terms,
        status="sent",
        created_by_user_id=user.id,
    )
    db.add(quote)

    # Rotate the request's single active tracking token. Only its hash is stored.
    raw_token = secrets.token_urlsafe(36)
    now = datetime.now(UTC)
    tracking = await db.scalar(
        select(ITServiceTrackingTokenModel).where(
            ITServiceTrackingTokenModel.request_id == request_item.id
        )
    )
    if tracking is None:
        tracking = ITServiceTrackingTokenModel(
            request_id=request_item.id,
            token_hash=_token_digest(raw_token),
            expires_at=now + timedelta(days=30),
        )
        db.add(tracking)
    else:
        tracking.token_hash = _token_digest(raw_token)
        tracking.expires_at = now + timedelta(days=30)
        tracking.revoked_at = None
        tracking.last_accessed_at = None

    request_item.status = "quoted"
    request_item.status_changed_at = now
    request_item.updated_by_user_id = user.id

    await db.flush()
    await db.refresh(quote)
    tracking_path = f"/it-services/track?token={raw_token}"

    # Send the offer to the registered account email before unlocking payment.
    if request_item.user_id is not None:
        recipient_row = (
            await db.execute(
                text("SELECT email FROM users WHERE id = :user_id"),
                {"user_id": request_item.user_id},
            )
        ).mappings().first()

        recipient_email = recipient_row["email"] if recipient_row else None
        if not recipient_email:
            raise HTTPException(409, "The requester has no registered email address.")

        public_url = (
            os.getenv("PUBLIC_WEB_URL")
            or os.getenv("NEXT_PUBLIC_SITE_URL")
            or "http://localhost:3000"
        ).rstrip("/")
        tracking_url = f"{public_url}{tracking_path}"

        offer_kind = (
            "Free Service - No Payment Required"
            if payload.offer_mode == "free_service"
            else "Direct payment offer"
            if payload.offer_mode == "direct_payment"
            else "Quotation - acceptance required before payment"
        )
        email_subject = f"MTNS Academy - IT Service Offer ({str(request_item.uuid)[:8]})"
        email_body = (
            f"Hello,\n\n"
            f"Your IT Service request has been reviewed.\n\n"
            f"Request reference: {request_item.uuid}\n"
            f"Offer type: {offer_kind}\n"
            f"Service payment: {'Free Service - No Payment Required' if payload.offer_mode == 'free_service' else 'Paid Service'}\n"
            f"Total amount: BDT {total}\n"
            f"Advance amount: BDT {advance}\n"
            f"Remaining amount: BDT {total - advance}\n"
            f"Validity: {validity.isoformat() if validity else 'As stated in the offer'}\n"
            f"Terms: {payload.terms or 'Please review the offer on the website.'}\n\n"
            f"Open your secure service page: {tracking_url}\n\n"
            f"MTNS Academy"
        )

        try:
            delivered = await send_email(
                recipient_email,
                email_subject,
                email_body,
            )
        except Exception as exc:
            raise HTTPException(
                503,
                "The offer email could not be delivered. Payment remains locked.",
            ) from exc

        if not delivered:
            raise HTTPException(
                503,
                "Email service is unavailable. Payment remains locked.",
            )

        request_item.confirmation_sent_at = datetime.now(UTC)
        request_item.confirmation_channel = "email"
        offer_history = list(request_item.communication_history or [])
        offer_history.append({"type": "service_offer_email", "channel": "email", "recipient": recipient_email, "status": "delivered", "offer_mode": payload.offer_mode, "sent_at": datetime.now(UTC).isoformat()})
        request_item.communication_history = offer_history

        if payload.offer_mode in {"direct_payment", "free_service"}:
            quote.status = "accepted"
            quote.accepted_at = datetime.now(UTC)

        await db.flush()


    return {
        "statusCode": 201,
        "data": {
            "quotation": serialize_quotation(quote),
            "tracking_token": raw_token,
            "tracking_path": tracking_path,
            "tracking_expires_at": tracking.expires_at.isoformat(),
        },
    }


@router.get(
    "/public/it-services/track/{token}",
    status_code=200,
    dependencies=[
        Depends(rate_limit(
            limit=30,
            window_seconds=3600,
            scope="public:it-services:tracking",
        ))
    ],
)
async def get_guest_it_service_tracking(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    tracking, request_item = await _get_valid_tracking_context(token, db)

    quote = await db.scalar(
        select(ITServiceQuotationModel)
        .where(ITServiceQuotationModel.request_id == request_item.id)
        .order_by(ITServiceQuotationModel.version.desc())
        .limit(1)
    )
    if quote is None:
        raise HTTPException(404, "No quotation is available yet.")

    now = datetime.now(UTC)
    if (
        quote.validity_date is not None
        and quote.validity_date <= now
        and quote.status == "sent"
    ):
        quote.status = "expired"

    payments = (
        await db.scalars(
            select(ITServicePaymentModel)
            .where(ITServicePaymentModel.quotation_id == quote.id)
            .order_by(ITServicePaymentModel.created_at.asc())
        )
    ).all()

    await db.flush()
    return {
        "statusCode": 200,
        "data": {
            "request": {
                "uuid": str(request_item.uuid),
                "name": request_item.name,
                "service": request_item.service_slug,
                "project_title": request_item.project_title,
                "status": request_item.status,
            },
            "quotation": serialize_quotation(quote),
            "payments": [
                {
                    "uuid": str(payment.uuid),
                    "stage": payment.payment_stage,
                    "amount": str(payment.amount),
                    "currency": payment.currency,
                    "status": payment.payment_status,
                    "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
                }
                for payment in payments
            ],
            "tracking_expires_at": tracking.expires_at.isoformat() if tracking.expires_at else None,
        },
    }


@router.post(
    "/public/it-services/track/{token}/accept",
    status_code=200,
    dependencies=[
        Depends(rate_limit(
            limit=10,
            window_seconds=3600,
            scope="public:it-services:quotation-accept",
        ))
    ],
)
async def accept_guest_it_service_quotation(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    _, request_item = await _get_valid_tracking_context(token, db)
    quote = await db.scalar(
        select(ITServiceQuotationModel)
        .where(ITServiceQuotationModel.request_id == request_item.id)
        .order_by(ITServiceQuotationModel.version.desc())
        .limit(1)
        .with_for_update()
    )
    if quote is None:
        raise HTTPException(404, "Quotation not found.")

    now = datetime.now(UTC)
    if quote.status != "sent":
        raise HTTPException(409, "This quotation is no longer available for acceptance.")
    if quote.validity_date is not None and quote.validity_date <= now:
        quote.status = "expired"
        await db.flush()
        raise HTTPException(409, "This quotation has expired.")

    quote.status = "accepted"
    quote.accepted_at = now
    await db.flush()

    return {
        "statusCode": 200,
        "data": {"quotation": serialize_quotation(quote)},
    }



# ---------------------------------------------------------------------------
# IT SERVICE PROJECTS AND MILESTONES
# ---------------------------------------------------------------------------

class CreateITProject(BaseModel):
    project_code: str = Field(min_length=2, max_length=40)
    start_date: datetime | None = None
    target_date: datetime | None = None
    project_manager_user_id: int | None = None
    internal_notes: str | None = Field(default=None, max_length=10000)


class CreateITMilestone(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    sequence: int = Field(ge=1)
    due_date: datetime | None = None


class UpdateITMilestone(BaseModel):
    status: Literal["pending", "in_progress", "completed", "blocked"]


@router.get(
    "/it-services/requests/{request_uuid}/project",
    dependencies=[Depends(require_permission("it_service_request:read"))],
)
async def get_it_service_project(
    request_uuid: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    can_manage: bool = Depends(has_permission("it_service_request:update")),
):
    request_item = await db.scalar(
        select(ITServiceRequestModel).where(
            ITServiceRequestModel.uuid == request_uuid
        )
    )
    if request_item is None or (not can_manage and request_item.user_id != current_user.id):
        raise HTTPException(404, "IT service request not found.")

    project = await db.scalar(
        select(ITServiceProjectModel).where(
            ITServiceProjectModel.request_id == request_item.id
        )
    )

    if project is None:
        return {"statusCode": 200, "data": None}

    return {
        "statusCode": 200,
        "data": {
            "uuid": str(project.uuid),
            "project_code": project.project_code,
            "status": project.status,
            "start_date": project.start_date.isoformat() if project.start_date else None,
            "target_date": project.target_date.isoformat() if project.target_date else None,
            "completed_at": project.completed_at.isoformat() if project.completed_at else None,
            **({
                "project_manager_user_id": project.project_manager_user_id,
                "internal_notes": project.internal_notes,
            } if can_manage else {}),
            "created_at": project.created_at.isoformat() if project.created_at else None,
            "updated_at": project.updated_at.isoformat() if project.updated_at else None,
        },
    }


@router.post(
    "/it-services/requests/{request_uuid}/project",
    status_code=201,
    dependencies=[Depends(require_permission("it_service_project:manage"))],
)
async def create_it_service_project(
    request_uuid: UUID,
    payload: CreateITProject,
    db: AsyncSession = Depends(get_db),
):

    request_item = await db.scalar(
        select(ITServiceRequestModel)
        .where(ITServiceRequestModel.uuid == request_uuid)
        .with_for_update()
    )
    if request_item is None:
        raise HTTPException(404, "IT service request not found.")

    if request_item.status not in {"quoted", "in_progress"}:
        raise HTTPException(
            409,
            "A project requires an accepted quotation and payment flow.",
        )

    existing = await db.scalar(
        select(ITServiceProjectModel).where(
            ITServiceProjectModel.request_id == request_item.id
        )
    )
    if existing is not None:
        raise HTTPException(409, "A project already exists for this request.")

    quote = await db.scalar(
        select(ITServiceQuotationModel)
        .where(
            ITServiceQuotationModel.request_id == request_item.id,
            ITServiceQuotationModel.status == "accepted",
        )
        .order_by(ITServiceQuotationModel.version.desc())
        .with_for_update()
    )
    if quote is None:
        raise HTTPException(409, "An accepted quotation is required.")

    # Verify advance from authoritative main payment records.
    required_advance = Decimal(str(quote.advance_amount or 0))
    verified_advance = Decimal("0.00")

    if required_advance > 0:
        advance_stage = await db.scalar(
            select(ITServicePaymentModel).where(
                ITServicePaymentModel.quotation_id == quote.id,
                ITServicePaymentModel.payment_stage == "advance",
            )
        )
        if advance_stage is None:
            raise HTTPException(
                409,
                "Verified advance payment is required before project creation.",
            )

        settled_payments = await db.scalars(
            select(PaymentModel).where(
                PaymentModel.it_service_payment_id == advance_stage.id,
                PaymentModel.status.in_(("succeeded", "partially_refunded")),
            )
        )

        for settled_payment in settled_payments:
            successful_refunds = await db.scalar(
                select(func.coalesce(func.sum(RefundModel.amount), 0)).where(
                    RefundModel.payment_id == settled_payment.id,
                    RefundModel.status == "succeeded",
                )
            )
            net_amount = max(
                Decimal("0.00"),
                Decimal(str(settled_payment.amount))
                - Decimal(str(successful_refunds or 0)),
            )
            verified_advance += net_amount

        if verified_advance < required_advance:
            raise HTTPException(
                409,
                "Verified advance payment is insufficient. Project creation is locked.",
            )

    if (
        payload.start_date is not None
        and payload.target_date is not None
        and payload.target_date < payload.start_date
    ):
        raise HTTPException(422, "Target date cannot be earlier than start date.")

    project = ITServiceProjectModel(
        request_id=request_item.id,
        quotation_id=quote.id,
        project_code=payload.project_code.strip(),
        status="active",
        start_date=payload.start_date,
        target_date=payload.target_date,
        project_manager_user_id=payload.project_manager_user_id,
        internal_notes=payload.internal_notes,
    )
    db.add(project)
    await db.flush()
    await db.refresh(project)

    return {
        "statusCode": 201,
        "data": {
            "uuid": str(project.uuid),
            "project_code": project.project_code,
            "status": project.status,
            "start_date": project.start_date.isoformat() if project.start_date else None,
            "target_date": project.target_date.isoformat() if project.target_date else None,
        },
    }


@router.get(
    "/it-services/projects/{project_uuid}/milestones",
    dependencies=[Depends(require_permission("it_service_request:read"))],
)
async def list_it_service_milestones(
    project_uuid: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_authenticated_user),
    can_manage: bool = Depends(has_permission("it_service_request:update")),
):
    project = await db.scalar(
        select(ITServiceProjectModel).where(
            ITServiceProjectModel.uuid == project_uuid
        )
    )
    if project is None:
        raise HTTPException(404, "IT project not found.")
    request_item = await db.scalar(select(ITServiceRequestModel).where(ITServiceRequestModel.id == project.request_id))
    if request_item is None or (not can_manage and request_item.user_id != current_user.id):
        raise HTTPException(404, "IT project not found.")

    rows = await db.scalars(
        select(ITServiceMilestoneModel)
        .where(ITServiceMilestoneModel.project_id == project.id)
        .order_by(ITServiceMilestoneModel.sequence.asc())
    )

    return {
        "statusCode": 200,
        "data": [
            {
                "uuid": str(row.uuid),
                "title": row.title,
                "description": row.description,
                "sequence": row.sequence,
                "status": row.status,
                "due_date": row.due_date.isoformat() if row.due_date else None,
                "completed_at": row.completed_at.isoformat() if row.completed_at else None,
                "has_deliverable": bool(row.deliverable_storage_key),
            }
            for row in rows.all()
        ],
    }


@router.post(
    "/it-services/projects/{project_uuid}/milestones",
    status_code=201,
    dependencies=[Depends(require_permission("it_service_project:manage"))],
)
async def create_it_service_milestone(
    project_uuid: UUID,
    payload: CreateITMilestone,
    db: AsyncSession = Depends(get_db),
):
    project = await db.scalar(
        select(ITServiceProjectModel)
        .where(ITServiceProjectModel.uuid == project_uuid)
        .with_for_update()
    )
    if project is None:
        raise HTTPException(404, "IT project not found.")

    duplicate = await db.scalar(
        select(ITServiceMilestoneModel).where(
            ITServiceMilestoneModel.project_id == project.id,
            ITServiceMilestoneModel.sequence == payload.sequence,
        )
    )
    if duplicate is not None:
        raise HTTPException(409, "Milestone sequence already exists.")

    row = ITServiceMilestoneModel(
        project_id=project.id,
        title=payload.title.strip(),
        description=payload.description,
        sequence=payload.sequence,
        status="pending",
        due_date=payload.due_date,
    )
    db.add(row)
    await db.flush()
    await db.refresh(row)

    return {
        "statusCode": 201,
        "data": {
            "uuid": str(row.uuid),
            "title": row.title,
            "sequence": row.sequence,
            "status": row.status,
        },
    }


@router.patch(
    "/it-services/milestones/{milestone_uuid}",
    dependencies=[Depends(require_permission("it_service_project:manage"))],
)
async def update_it_service_milestone(
    milestone_uuid: UUID,
    payload: UpdateITMilestone,
    db: AsyncSession = Depends(get_db),
):
    row = await db.scalar(
        select(ITServiceMilestoneModel)
        .where(ITServiceMilestoneModel.uuid == milestone_uuid)
        .with_for_update()
    )
    if row is None:
        raise HTTPException(404, "IT milestone not found.")

    row.status = payload.status
    if payload.status == "completed":
        row.completed_at = datetime.now(UTC)
    else:
        row.completed_at = None

    await db.flush()

    return {
        "statusCode": 200,
        "data": {
            "uuid": str(row.uuid),
            "status": row.status,
            "has_deliverable": bool(row.deliverable_storage_key),
            "completed_at": row.completed_at.isoformat() if row.completed_at else None,
        },
    }

from app.modules.payment.api.dependencies import (
    get_initiate_guest_it_service_payment_use_case,
)
from app.modules.payment.domain.exceptions import (
    PaymentNotFoundError,
    PaymentNotPayableError,
    UnknownPaymentProviderError,
)
from app.modules.it_services.use_cases.initiate_guest_payment import (
    InitiateGuestITServicePaymentCommand,
    InitiateGuestITServicePaymentUseCase,
)


class InitiateGuestITServicePaymentRequest(BaseModel):
    tracking_token: str = Field(min_length=20, max_length=256)
    payment_stage: Literal["advance", "final"]


@router.post(
    "/public/it-services/payments/initiate",
    status_code=200,
    dependencies=[
        Depends(
            rate_limit_by_user(
                limit=10,
                window_seconds=3600,
                scope="public:it-services:payment-initiate",
            )
        )
    ],
)
async def initiate_guest_it_service_payment(
    payload: InitiateGuestITServicePaymentRequest,
    use_case: InitiateGuestITServicePaymentUseCase = Depends(
        get_initiate_guest_it_service_payment_use_case
    ),
):
    try:
        result = await use_case.execute(
            InitiateGuestITServicePaymentCommand(
                tracking_token=payload.tracking_token,
                payment_stage=payload.payment_stage,
            )
        )
    except PaymentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PaymentNotPayableError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except UnknownPaymentProviderError as exc:
        raise HTTPException(status_code=503, detail="Payment gateway unavailable.") from exc

    return {
        "payment_uuid": result.payment_uuid,
        "stage_payment_uuid": result.stage_payment_uuid,
        "payment_stage": result.payment_stage,
        "amount": str(result.amount),
        "currency": result.currency,
        "redirect_url": result.redirect_url,
        "reused": result.reused,
    }

from app.modules.service_deliverables.api.router import build_deliverables_router
router.include_router(build_deliverables_router('it'))

