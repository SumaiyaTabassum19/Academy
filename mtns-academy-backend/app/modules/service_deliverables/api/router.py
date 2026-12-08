import hashlib
import os
import re
import secrets
import html
from datetime import UTC, datetime, timedelta
import uuid
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_authenticated_user, require_permission
from app.core.database import get_db
from app.core.settings import settings
from app.core.email import send_email
from app.modules.service_deliverables.infrastructure.persistence.models import (
    ServiceDeliverableModel,
    ServiceDeliverableVersionModel,
    ServiceDeliverableReviewModel,
    ITServiceDeliveryTrackingTokenModel,
    RDServiceDeliveryTrackingTokenModel,
)

from app.modules.it_services.infrastructure.persistence.models import (
    ITServiceRequestModel,
    ITServiceProjectModel,
)
from app.modules.it_services.infrastructure.persistence.quotation_models import (
    ITServiceQuotationModel,
    ITServicePaymentModel,
)
from app.modules.rd_services.infrastructure.persistence.models import (
    RDServiceRequestModel,
    RDServiceProjectModel,
    RDServiceQuotationModel,
    RDServicePaymentModel,
)
from app.modules.payment.infrastructure.persistence.models import PaymentModel, RefundModel


UPLOAD_ROOT = Path(os.getenv("PRIVATE_UPLOAD_ROOT", "/app/private_uploads"))
MAX_FILE_SIZE = 100 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv",
    ".zip", ".png", ".jpg", ".jpeg", ".webp",
    ".txt", ".md", ".py", ".js", ".jsx", ".ts", ".tsx",
    ".html", ".css", ".json", ".sql", ".xml", ".yaml", ".yml",
    ".ppt", ".pptx",
}

MODULES = {
    "it": {
        "request": ITServiceRequestModel,
        "project": ITServiceProjectModel,
        "quotation": ITServiceQuotationModel,
        "stage_payment": ITServicePaymentModel,
        "payment_fk": "it_service_payment_id",
        "permission": "it_service_project:manage",
        "prefix": "/it-services",
        "delivery_token": ITServiceDeliveryTrackingTokenModel,
    },
    "rd": {
        "request": RDServiceRequestModel,
        "project": RDServiceProjectModel,
        "quotation": RDServiceQuotationModel,
        "stage_payment": RDServicePaymentModel,
        "payment_fk": "rd_service_payment_id",
        "permission": "rd_service_project:manage",
        "prefix": "/rd-services",
        "delivery_token": RDServiceDeliveryTrackingTokenModel,
    },
}


def _uid(user):
    value = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    if value is None:
        value = user.get("user_id") if isinstance(user, dict) else getattr(user, "user_id", None)
    if value is None:
        raise HTTPException(401, "Authenticated user ID is unavailable")
    return int(value)


def _serialize_version(row):
    return {
        "uuid": str(row.id),
        "version_number": row.version_number,
        "title": row.title,
        "original_filename": row.original_filename,
        "mime_type": row.mime_type,
        "file_size": row.file_size,
        "sha256": row.sha256,
        "change_note": row.change_note,
        "review_note": row.review_note,
        "status": row.status,
        "created_by_user_id": row.created_by_user_id,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "has_document_content": bool(row.content_markdown or row.content_html),
        "has_file": bool(row.storage_key),
    }


def _serialize_deliverable(row):
    return {
        "uuid": str(row.id),
        "module": row.module,
        "request_uuid": str(row.request_uuid),
        "project_uuid": str(row.project_uuid),
        "title": row.title,
        "description": row.description,
        "service_slug": row.service_slug,
        "status": row.status,
        "ready_for_delivery": row.ready_for_delivery,
        "checklist": row.checklist or {},
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


async def _project_context(db, module, project_uuid):
    cfg = MODULES[module]
    project = await db.scalar(
        select(cfg["project"]).where(cfg["project"].uuid == project_uuid)
    )
    if not project:
        raise HTTPException(404, "Project not found")

    request = await db.get(cfg["request"], project.request_id)
    if not request:
        raise HTTPException(404, "Service request not found")

    quotation = await db.scalar(
        select(cfg["quotation"])
        .where(
            cfg["quotation"].request_id == request.id,
            cfg["quotation"].status == "accepted",
        )
        .order_by(cfg["quotation"].version.desc())
        .limit(1)
    )
    if not quotation:
        raise HTTPException(409, "An accepted quotation is required")

    return project, request, quotation


async def _verified_balance(db, module, quotation):
    cfg = MODULES[module]
    stage_rows = (
        await db.scalars(
            select(cfg["stage_payment"]).where(
                cfg["stage_payment"].quotation_id == quotation.id
            )
        )
    ).all()

    verified_net = Decimal("0")

    for stage in stage_rows:
        fk_column = getattr(PaymentModel, cfg["payment_fk"])
        payments = (
            await db.scalars(
                select(PaymentModel).where(
                    fk_column == stage.id,
                    PaymentModel.status.in_(("succeeded", "partially_refunded")),
                )
            )
        ).all()

        for payment in payments:
            refunded = await db.scalar(
                select(func.coalesce(func.sum(RefundModel.amount), 0)).where(
                    RefundModel.payment_id == payment.id,
                    RefundModel.status == "succeeded",
                )
            )
            net = Decimal(str(payment.amount or 0)) - Decimal(str(refunded or 0))
            verified_net += max(net, Decimal("0"))

    total = Decimal(str(quotation.total_amount or 0))
    return max(total - verified_net, Decimal("0"))


def build_deliverables_router(module: str):
    if module not in MODULES:
        raise ValueError("Unsupported deliverables module")

    cfg = MODULES[module]
    router = APIRouter()
    admin = Depends(require_permission(cfg["permission"]))

    @router.get(f"{cfg['prefix']}/requests/{{request_uuid}}/deliverables")
    async def list_student_deliverables(
        request_uuid: uuid.UUID,
        db: AsyncSession = Depends(get_db),
        user=Depends(require_authenticated_user),
    ):
        request_model = cfg["request"]
        request_item = await db.scalar(
            select(request_model).where(request_model.uuid == request_uuid)
        )
        if (
            not request_item
            or request_item.user_id is None
            or request_item.user_id != _uid(user)
        ):
            raise HTTPException(404, "Service request not found")

        project = await db.scalar(
            select(cfg["project"]).where(
                cfg["project"].request_id == request_item.id
            )
        )
        if not project:
            return {"items": []}

        quotation = await db.scalar(
            select(cfg["quotation"])
            .where(
                cfg["quotation"].request_id == request_item.id,
                cfg["quotation"].status == "accepted",
            )
            .order_by(cfg["quotation"].version.desc())
            .limit(1)
        )
        if not quotation or await _verified_balance(db, module, quotation) > 0:
            return {"items": []}

        rows = (
            await db.scalars(
                select(ServiceDeliverableModel)
                .where(
                    ServiceDeliverableModel.module == module,
                    ServiceDeliverableModel.project_uuid == project.uuid,
                    ServiceDeliverableModel.ready_for_delivery.is_(True),
                    ServiceDeliverableModel.status.in_(("approved", "submitted")),
                )
                .order_by(ServiceDeliverableModel.created_at.desc())
            )
        ).all()

        result = []
        for row in rows:
            versions = (
                await db.scalars(
                    select(ServiceDeliverableVersionModel)
                    .where(ServiceDeliverableVersionModel.deliverable_id == row.id)
                    .order_by(ServiceDeliverableVersionModel.version_number.desc())
                )
            ).all()
            approved_versions = [
                version for version in versions
                if version.status in ("approved", "submitted")
            ]
            if not approved_versions or not approved_versions[0].storage_key:
                continue

            item = _serialize_deliverable(row)
            item["versions"] = [_serialize_version(v) for v in versions]
            item["download_url"] = (
                f"{cfg['prefix']}/deliverables/{row.id}/download"
            )
            result.append(item)

        return {"items": result}
    @router.get(f"{cfg['prefix']}/projects/{{project_uuid}}/deliverables")
    async def list_deliverables(
        project_uuid: uuid.UUID,
        db: AsyncSession = Depends(get_db),
        user=admin,
    ):
        await _project_context(db, module, project_uuid)

        rows = (
            await db.scalars(
                select(ServiceDeliverableModel)
                .where(
                    ServiceDeliverableModel.module == module,
                    ServiceDeliverableModel.project_uuid == project_uuid,
                )
                .order_by(ServiceDeliverableModel.created_at.desc())
            )
        ).all()

        result = []
        for row in rows:
            versions = (
                await db.scalars(
                    select(ServiceDeliverableVersionModel)
                    .where(ServiceDeliverableVersionModel.deliverable_id == row.id)
                    .order_by(ServiceDeliverableVersionModel.version_number.desc())
                )
            ).all()
            item = _serialize_deliverable(row)
            item["versions"] = [_serialize_version(v) for v in versions]
            result.append(item)

        return {"items": result}

    @router.get(f"{cfg['prefix']}/deliverable-templates")
    async def deliverable_templates(user=admin):
        return {
            "module": module,
            "templates": [
                {
                    "key": "requirements",
                    "title": "Requirements checklist",
                    "items": [
                        "Requirements reviewed",
                        "Scope confirmed",
                        "Deliverables checked",
                        "Quality review completed",
                        "Final files verified",
                    ],
                },
                {
                    "key": "technical",
                    "title": "Technical delivery checklist",
                    "items": [
                        "Source files included",
                        "Documentation included",
                        "Configuration reviewed",
                        "Security review completed",
                        "Client handover prepared",
                    ],
                },
            ],
        }

    @router.post(f"{cfg['prefix']}/projects/{{project_uuid}}/deliverables")
    async def create_deliverable(
        project_uuid: uuid.UUID,
        title: str = Form(...),
        description: str | None = Form(None),
        service_slug: str | None = Form(None),
        checklist: str | None = Form(None),
        content_markdown: str | None = Form(None),
        content_html: str | None = Form(None),
        change_note: str | None = Form(None),
        upload: UploadFile | None = File(None),
        db: AsyncSession = Depends(get_db),
        user=admin,
    ):
        project, request, quotation = await _project_context(db, module, project_uuid)

        if not title.strip():
            raise HTTPException(422, "Title is required")

        try:
            checklist_data = __import__("json").loads(checklist) if checklist else {}
            if not isinstance(checklist_data, dict):
                raise ValueError()
        except Exception:
            raise HTTPException(422, "Checklist must be a JSON object")

        row = ServiceDeliverableModel(
            module=module,
            request_uuid=request.uuid,
            project_uuid=project.uuid,
            title=title.strip(),
            description=description,
            service_slug=service_slug,
            status="draft",
            ready_for_delivery=False,
            checklist=checklist_data,
            created_by_user_id=_uid(user),
        )
        db.add(row)
        await db.flush()

        version = await _new_version(
            db, row, title.strip(), content_markdown, content_html,
            change_note, upload, _uid(user),
        )
        await db.commit()
        await db.refresh(row)

        result = _serialize_deliverable(row)
        result["versions"] = [_serialize_version(version)]
        return result

    @router.post(f"{cfg['prefix']}/deliverables/{{deliverable_uuid}}/versions")
    async def create_version(
        deliverable_uuid: uuid.UUID,
        title: str = Form(...),
        content_markdown: str | None = Form(None),
        content_html: str | None = Form(None),
        change_note: str | None = Form(None),
        upload: UploadFile | None = File(None),
        db: AsyncSession = Depends(get_db),
        user=admin,
    ):
        row = await db.scalar(
            select(ServiceDeliverableModel).where(
                ServiceDeliverableModel.id == deliverable_uuid,
                ServiceDeliverableModel.module == module,
            )
        )
        if not row:
            raise HTTPException(404, "Deliverable not found")

        version = await _new_version(
            db, row, title.strip(), content_markdown, content_html,
            change_note, upload, _uid(user),
        )
        row.title = title.strip()
        row.status = "draft"
        row.ready_for_delivery = False
        await db.commit()
        await db.refresh(version)
        return _serialize_version(version)

    @router.patch(f"{cfg['prefix']}/deliverables/{{deliverable_uuid}}/review")
    async def review_deliverable(
        deliverable_uuid: uuid.UUID,
        action: str = Form(...),
        note: str | None = Form(None),
        version_uuid: uuid.UUID | None = Form(None),
        db: AsyncSession = Depends(get_db),
        user=admin,
    ):
        allowed = {
            "submitted_for_review": "under_review",
            "revision_required": "revision_required",
            "approved": "approved",
            "submitted": "submitted",
        }
        if action not in allowed:
            raise HTTPException(422, "Invalid review action")

        row = await db.scalar(
            select(ServiceDeliverableModel).where(
                ServiceDeliverableModel.id == deliverable_uuid,
                ServiceDeliverableModel.module == module,
            )
        )
        if not row:
            raise HTTPException(404, "Deliverable not found")

        version_query = select(ServiceDeliverableVersionModel).where(
            ServiceDeliverableVersionModel.deliverable_id == row.id
        )
        if version_uuid:
            version_query = version_query.where(ServiceDeliverableVersionModel.id == version_uuid)
        version = await db.scalar(
            version_query.order_by(ServiceDeliverableVersionModel.version_number.desc()).limit(1)
        )
        if not version:
            raise HTTPException(409, "Deliverable has no version")

        latest_version = await db.scalar(
            select(ServiceDeliverableVersionModel)
            .where(ServiceDeliverableVersionModel.deliverable_id == row.id)
            .order_by(ServiceDeliverableVersionModel.version_number.desc())
            .limit(1)
        )
        if not latest_version or version.id != latest_version.id:
            raise HTTPException(409, "Only the latest version can be reviewed")

        row.status = allowed[action]
        version.status = allowed[action]
        version.review_note = note

        db.add(ServiceDeliverableReviewModel(
            deliverable_id=row.id,
            version_id=version.id,
            action=action,
            note=note,
            actor_user_id=_uid(user),
        ))
        await db.commit()
        return {"uuid": str(row.id), "status": row.status}

    @router.patch(f"{cfg['prefix']}/deliverables/{{deliverable_uuid}}/ready")
    async def set_ready_for_delivery(
        deliverable_uuid: uuid.UUID,
        ready: bool = Form(...),
        db: AsyncSession = Depends(get_db),
        user=admin,
    ):
        row = await db.scalar(
            select(ServiceDeliverableModel).where(
                ServiceDeliverableModel.id == deliverable_uuid,
                ServiceDeliverableModel.module == module,
            )
        )
        if not row:
            raise HTTPException(404, "Deliverable not found")

        versions = (
            await db.scalars(
                select(ServiceDeliverableVersionModel)
                .where(ServiceDeliverableVersionModel.deliverable_id == row.id)
                .order_by(ServiceDeliverableVersionModel.version_number.desc())
            )
        ).all()

        if ready and row.status not in ("approved", "submitted"):
            raise HTTPException(
                409,
                "Only approved or submitted deliverables can be marked ready",
            )

        if ready and not versions:
            raise HTTPException(409, "Deliverable has no version")

        if ready and versions[0].status not in ("approved", "submitted"):
            raise HTTPException(
                409,
                "Latest version must be approved before delivery",
            )

        was_ready = bool(row.ready_for_delivery)
        should_notify = bool(ready and not was_ready)

        row.ready_for_delivery = ready

        if versions:
            db.add(
                ServiceDeliverableReviewModel(
                    deliverable_id=row.id,
                    version_id=versions[0].id,
                    action="ready_for_delivery",
                    note="Ready for delivery" if ready else "Delivery readiness revoked",
                    actor_user_id=_uid(user),
                )
            )

        notification_sent = False
        notification_status = "not_required"

        raw_token = None
        recipient_email = None
        tracking_url = None

        if should_notify:
            request_item = await db.scalar(
                select(cfg["request"]).where(
                    cfg["request"].uuid == row.request_uuid
                )
            )

            if request_item and request_item.user_id is not None:
                recipient_row = (
                    await db.execute(
                        text("SELECT email FROM users WHERE id = :user_id"),
                        {"user_id": request_item.user_id},
                    )
                ).mappings().first()

                recipient_email = (
                    str(recipient_row["email"]).strip()
                    if recipient_row and recipient_row.get("email")
                    else None
                )

                if recipient_email:
                    token_model = cfg["delivery_token"]

                    raw_token = secrets.token_urlsafe(36)
                    now = datetime.now(UTC)

                    tracking = await db.scalar(
                        select(token_model).where(
                            token_model.request_id == request_item.id
                        )
                    )

                    if tracking is None:
                        tracking = token_model(
                            request_id=request_item.id,
                            token_hash=hashlib.sha256(
                                raw_token.encode("utf-8")
                            ).hexdigest(),
                            expires_at=now + timedelta(days=30),
                        )
                        db.add(tracking)
                    else:
                        tracking.token_hash = hashlib.sha256(
                            raw_token.encode("utf-8")
                        ).hexdigest()
                        tracking.expires_at = now + timedelta(days=30)
                        tracking.revoked_at = None
                        tracking.last_accessed_at = None

                    public_url = (
                        getattr(settings, "PUBLIC_WEB_URL", None)
                        or "http://localhost:3000"
                    ).rstrip("/")

                    tracking_path = (
                        f"/{module}-services/delivery?delivery_token={raw_token}"
                    )
                    tracking_url = f"{public_url}{tracking_path}"
                    notification_status = "pending"
                else:
                    notification_status = "email_unavailable"
            else:
                notification_status = "no_registered_student"

        # Save Ready status, review history and token before attempting email.
        await db.commit()

        if should_notify and recipient_email and tracking_url:
            module_label = "IT Service" if module == "it" else "R&D Service"
            subject = f"MTNS Academy | Your {module_label} is Ready for Delivery"

            safe_title = html.escape(row.title or "Your service deliverable")
            safe_url = html.escape(tracking_url, quote=True)

            body_text = (
                f"Your {module_label} deliverable is ready.\n\n"
                f"Deliverable: {row.title}\n"
                f"Please sign in with your registered account to view and "
                f"download your files:\n{tracking_url}\n\n"
                "For security, this tracking link expires in 30 days. "
                "Your account login is required to access deliverables."
            )

            body_html = f"""
            <div style="font-family:Arial,sans-serif;line-height:1.6;color:#222">
              <h2>Your {module_label} is ready for delivery</h2>
              <p>Your service deliverable is now available.</p>
              <p><strong>Deliverable:</strong> {safe_title}</p>
              <p>
                <a href="{safe_url}"
                   style="display:inline-block;padding:12px 20px;
                   background:#155eef;color:#fff;text-decoration:none;
                   border-radius:6px">
                  View Service Deliverables
                </a>
              </p>
              <p>Please sign in with your registered account to view
              and download your files.</p>
              <p style="font-size:12px;color:#666">
                This tracking link expires in 30 days.
              </p>
              <p>MTNS Academy</p>
            </div>
            """

            try:
                notification_sent = bool(
                    await send_email(
                        recipient_email,
                        subject,
                        body_text,
                        body_html=body_html,
                    )
                )
                notification_status = (
                    "sent" if notification_sent else "provider_not_confirmed"
                )
            except Exception:
                # Delivery remains Ready even if the email provider fails.
                notification_status = "failed"

        return {
            "uuid": str(row.id),
            "ready_for_delivery": row.ready_for_delivery,
            "notification_sent": notification_sent,
            "notification_status": notification_status,
        }
    @router.get(f"{cfg['prefix']}/deliverables/{{deliverable_uuid}}/download")
    async def download_deliverable(
        deliverable_uuid: uuid.UUID,
        db: AsyncSession = Depends(get_db),
        user=Depends(require_authenticated_user),
    ):
        row = await db.scalar(
            select(ServiceDeliverableModel).where(
                ServiceDeliverableModel.id == deliverable_uuid,
                ServiceDeliverableModel.module == module,
            )
        )
        if not row:
            raise HTTPException(404, "Deliverable not found")

        request_model = cfg["request"]
        request = await db.scalar(
            select(request_model).where(request_model.uuid == row.request_uuid)
        )
        if not request or request.user_id is None or request.user_id != _uid(user):
            raise HTTPException(404, "Deliverable not found")

        if not row.ready_for_delivery:
            raise HTTPException(403, "Deliverable is not ready for delivery")

        if row.status not in ("approved", "submitted"):
            raise HTTPException(403, "Deliverable has not been approved")

        quotation = await db.scalar(
            select(cfg["quotation"])
            .where(
                cfg["quotation"].request_id == request.id,
                cfg["quotation"].status == "accepted",
            )
            .order_by(cfg["quotation"].version.desc())
            .limit(1)
        )
        if not quotation:
            raise HTTPException(403, "Accepted quotation not found")

        balance = await _verified_balance(db, module, quotation)
        if balance > 0:
            raise HTTPException(
                402,
                detail={
                    "code": "FINAL_BALANCE_DUE",
                    "message": "Final balance must be paid before download",
                    "remaining_balance": str(balance),
                    "currency": quotation.currency,
                },
            )

        version = await db.scalar(
            select(ServiceDeliverableVersionModel)
            .where(ServiceDeliverableVersionModel.deliverable_id == row.id)
            .order_by(ServiceDeliverableVersionModel.version_number.desc())
            .limit(1)
        )
        if not version or version.status not in ("approved", "submitted"):
            raise HTTPException(403, "Latest version has not been approved")

        if not version.storage_key:
            raise HTTPException(404, "No downloadable file is attached to this deliverable")

        path = (UPLOAD_ROOT / version.storage_key).resolve()
        root = UPLOAD_ROOT.resolve()
        if root not in path.parents or not path.is_file():
            raise HTTPException(404, "Stored file not found")

        return FileResponse(
            path=str(path),
            filename=version.original_filename or "deliverable",
            media_type=version.mime_type or "application/octet-stream",
        )


    @router.get(f"/public{cfg['prefix']}/delivery-tracking/{{token}}")
    async def get_delivery_tracking(token: str, db: AsyncSession = Depends(get_db)):
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        tracking = await db.scalar(
            select(cfg["delivery_token"]).where(
                cfg["delivery_token"].token_hash == digest
            )
        )
        now = datetime.now(UTC)
        if (
            tracking is None
            or tracking.revoked_at is not None
            or tracking.expires_at <= now
        ):
            raise HTTPException(404, "Delivery tracking link is invalid or expired")

        request_item = await db.get(cfg["request"], tracking.request_id)
        if request_item is None:
            raise HTTPException(404, "Service request not found")

        tracking.last_accessed_at = now
        await db.commit()

        return {
            "data": {
                "request": {
                    "uuid": str(request_item.uuid),
                    "project_title": getattr(request_item, "project_title", None),
                    "status": request_item.status,
                },
                "tracking_expires_at": tracking.expires_at.isoformat(),
            }
        }

    return router


async def _new_version(
    db, deliverable, title, content_markdown, content_html,
    change_note, upload, user_id,
):
    current = await db.scalar(
        select(func.coalesce(func.max(ServiceDeliverableVersionModel.version_number), 0))
        .where(ServiceDeliverableVersionModel.deliverable_id == deliverable.id)
    )
    storage_key = None
    filename = None
    mime_type = None
    file_size = None
    sha256 = None

    if upload is not None:
        filename = Path(upload.filename or "upload").name
        extension = Path(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(415, f"File type not allowed: {extension}")

        folder = Path("service_deliverables") / deliverable.module / str(deliverable.id)
        destination_dir = UPLOAD_ROOT / folder
        destination_dir.mkdir(parents=True, exist_ok=True)

        safe_name = f"{uuid.uuid4().hex}{extension}"
        destination = destination_dir / safe_name
        digest = hashlib.sha256()
        size = 0

        try:
            with destination.open("wb") as output:
                while True:
                    chunk = await upload.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MAX_FILE_SIZE:
                        raise HTTPException(413, "Maximum file size is 100 MB")
                    digest.update(chunk)
                    output.write(chunk)
        except Exception:
            destination.unlink(missing_ok=True)
            raise

        storage_key = str(folder / safe_name)
        mime_type = upload.content_type or "application/octet-stream"
        file_size = size
        sha256 = digest.hexdigest()

    if not upload and not (content_markdown or content_html):
        raise HTTPException(422, "Provide document content or upload a file")

    version = ServiceDeliverableVersionModel(
        deliverable_id=deliverable.id,
        version_number=int(current or 0) + 1,
        title=title,
        content_markdown=content_markdown,
        content_html=content_html,
        original_filename=filename,
        storage_key=storage_key,
        mime_type=mime_type,
        file_size=file_size,
        sha256=sha256,
        change_note=change_note,
        status="draft",
        created_by_user_id=user_id,
    )
    db.add(version)
    await db.flush()
    return version


