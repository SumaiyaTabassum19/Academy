"""Admin-only email provider configuration and delivery log API."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_permission
from app.core.database import get_db
from app.core.email import send_email
from app.core.exceptions import AppException
from app.core.response import CleanRoute, SuccessEnvelope
from app.modules.email.application.delivery import send_provider_email
from app.modules.email.application.encryption import encrypt_email_password
from app.modules.email.infrastructure.persistence.models import (
    EmailDeliveryLogModel,
    EmailProviderConfigModel,
)
from app.modules.email.api.schemas import (
    EmailDeliveryLogResponse,
    EmailProviderCreate,
    EmailProviderResponse,
    EmailProviderUpdate,
    EmailTestRequest,
    EmailTestResponse,
)

router = APIRouter(
    prefix="/email",
    tags=["email"],
    route_class=CleanRoute,
    dependencies=[Depends(require_permission("email:manage"))],
)


def _provider_response(provider: EmailProviderConfigModel) -> dict:
    return {
        "uuid": provider.uuid,
        "provider_type": provider.provider_type,
        "display_name": provider.display_name,
        "host": provider.host,
        "port": provider.port,
        "username": provider.username,
        "from_email": provider.from_email,
        "from_name": provider.from_name,
        "security_mode": provider.security_mode,
        "enabled": provider.enabled,
        "role": provider.role,
        "password_configured": bool(provider.encrypted_password),
    }


async def _get_provider(
    session: AsyncSession,
    provider_uuid: UUID,
) -> EmailProviderConfigModel:
    result = await session.execute(
        select(EmailProviderConfigModel).where(
            EmailProviderConfigModel.uuid == provider_uuid,
            EmailProviderConfigModel.deleted_at.is_(None),
        )
    )
    provider = result.scalar_one_or_none()
    if provider is None:
        raise AppException("EMAIL_PROVIDER_NOT_FOUND", 404, "Email provider not found.")
    return provider


@router.get("/providers", response_model=SuccessEnvelope[list[EmailProviderResponse]])
async def list_email_providers(
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        select(EmailProviderConfigModel)
        .where(EmailProviderConfigModel.deleted_at.is_(None))
        .order_by(EmailProviderConfigModel.created_at.desc())
    )
    return {
        "statusCode": 200,
        "data": [_provider_response(item) for item in result.scalars().all()],
    }


@router.post(
    "/providers",
    response_model=SuccessEnvelope[EmailProviderResponse],
    status_code=201,
)
async def create_email_provider(
    payload: EmailProviderCreate,
    session: AsyncSession = Depends(get_db),
):
    provider = EmailProviderConfigModel(
        provider_type=payload.provider_type,
        display_name=payload.display_name,
        host=payload.host,
        port=payload.port,
        username=payload.username,
        encrypted_password=encrypt_email_password(payload.password),
        from_email=str(payload.from_email),
        from_name=payload.from_name,
        security_mode=payload.security_mode,
        enabled=payload.enabled,
        role=payload.role,
    )
    session.add(provider)
    try:
        await session.commit()
        await session.refresh(provider)
    except IntegrityError as exc:
        await session.rollback()
        raise AppException(
            "EMAIL_PROVIDER_ROLE_CONFLICT",
            409,
            "A provider already occupies this role. Change or remove that provider first.",
        ) from exc

    return {"statusCode": 201, "data": _provider_response(provider)}


@router.patch(
    "/providers/{provider_uuid}",
    response_model=SuccessEnvelope[EmailProviderResponse],
)
async def update_email_provider(
    provider_uuid: UUID,
    payload: EmailProviderUpdate,
    session: AsyncSession = Depends(get_db),
):
    provider = await _get_provider(session, provider_uuid)
    changes = payload.model_dump(exclude_unset=True)

    if "password" in changes:
        password = changes.pop("password")
        if password:
            changes["encrypted_password"] = encrypt_email_password(password)

    if "from_email" in changes and changes["from_email"] is not None:
        changes["from_email"] = str(changes["from_email"])

    for field, value in changes.items():
        if value is not None:
            setattr(provider, field, value)

    try:
        await session.commit()
        await session.refresh(provider)
    except IntegrityError as exc:
        await session.rollback()
        raise AppException(
            "EMAIL_PROVIDER_ROLE_CONFLICT",
            409,
            "A provider already occupies this role. Change or remove that provider first.",
        ) from exc

    return {"statusCode": 200, "data": _provider_response(provider)}


@router.delete(
    "/providers/{provider_uuid}",
    response_model=SuccessEnvelope[dict],
)
async def delete_email_provider(
    provider_uuid: UUID,
    session: AsyncSession = Depends(get_db),
):
    provider = await _get_provider(session, provider_uuid)
    provider.deleted_at = datetime.now(timezone.utc)
    provider.role = "none"
    await session.commit()
    return {"statusCode": 200, "data": {"deleted": True}}


@router.post(
    "/providers/{provider_uuid}/test",
    response_model=SuccessEnvelope[EmailTestResponse],
)
async def test_email_provider(
    provider_uuid: UUID,
    payload: EmailTestRequest,
    session: AsyncSession = Depends(get_db),
):
    provider = await _get_provider(session, provider_uuid)
    try:
        await send_provider_email(
            provider,
            str(payload.to_email),
            "MTNS Academy SMTP configuration test",
            "This is a test email sent because an administrator explicitly requested it.",
        )
    except Exception as exc:
        raise AppException(
            "EMAIL_PROVIDER_TEST_FAILED",
            502,
            "The selected provider could not send the test email. Check the delivery logs.",
        ) from exc

    return {
        "statusCode": 200,
        "data": {"sent": True, "message": "Test email sent successfully."},
    }


@router.get(
    "/logs",
    response_model=SuccessEnvelope[list[EmailDeliveryLogResponse]],
)
async def list_email_delivery_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None, pattern="^(sent|failed)$"),
    session: AsyncSession = Depends(get_db),
):
    query = select(EmailDeliveryLogModel).order_by(
        EmailDeliveryLogModel.attempted_at.desc()
    )
    if status:
        query = query.where(EmailDeliveryLogModel.status == status)

    result = await session.execute(query.offset(offset).limit(limit))
    return {
        "statusCode": 200,
        "data": result.scalars().all(),
    }
