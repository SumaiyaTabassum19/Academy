from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.settings import settings

from app.core.auth import require_authenticated
from app.core.exceptions import AppException
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.otp.api.dependencies import get_generate_otp_use_case, get_validate_otp_use_case
from app.modules.otp.api.schemas import (
    SendPhoneOtpResponse,
    ValidateOtpRequest,
    ValidateOtpResponse,
    VerifyPhoneOtpRequest,
    VerifyPhoneOtpResponse,
)
from app.modules.otp.cqrs.command import GenerateOtpCommand, ValidateOtpCommand
from app.modules.otp.domain.value_objects import OtpType
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.notification.infrastructure.senders.whatsapp_otp import send_whatsapp_otp
from app.modules.otp.domain.exceptions import InvalidOtpError, OtpAlreadyUsedError, OtpExpiredError
from app.modules.otp.use_cases.validate_otp import ValidateOtpUseCase

router = APIRouter(prefix="/auth/otp", tags=["otp"], route_class=CleanRoute)

OTP_EXCEPTIONS: dict[type[Exception], tuple[str, int]] = {
    InvalidOtpError: ("INVALID_OTP", status.HTTP_401_UNAUTHORIZED),
    OtpExpiredError: ("OTP_EXPIRED", status.HTTP_401_UNAUTHORIZED),
    OtpAlreadyUsedError: ("OTP_ALREADY_USED", status.HTTP_401_UNAUTHORIZED),
}


def _map_otp_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in OTP_EXCEPTIONS:
        code, http_status = OTP_EXCEPTIONS[exc_class]
        return AppException(code=code, status_code=http_status, detail=str(exc))
    return AppException(code="OTP_ERROR", status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post(
    "/validate",
    response_model=SuccessEnvelope[ValidateOtpResponse],
    status_code=status.HTTP_200_OK,
    responses={
        401: {"model": ErrorEnvelope, "description": "Invalid, expired, or already-used OTP"},
        403: {"model": ErrorEnvelope, "description": "Cannot validate another user's OTP"},
    },
    summary="Validate an OTP code",
)
async def validate_otp(
    request: ValidateOtpRequest,
    identity: str = Depends(require_authenticated),
    use_case: ValidateOtpUseCase = Depends(get_validate_otp_use_case),
):
    """Validate a one-time password (OTP) for a user.

    Checks the cache first for fast validation; falls back to the database
    hash check. The OTP is marked as used on success.
    """
    if request.user_uuid != identity:
        raise AppException(code="OTP_OWNER_MISMATCH", status_code=403, detail="Cannot validate another user's OTP.")
    if request.otp_type == OtpType.PHONE_VERIFY:
        raise AppException(
            code="USE_PHONE_VERIFY_ENDPOINT",
            status_code=400,
            detail="Use the dedicated phone verification endpoint.",
        )
    command = request.to_command()
    try:
        result = await use_case.execute(command)
    except (InvalidOtpError, OtpExpiredError, OtpAlreadyUsedError) as e:
        raise _map_otp_error(e) from e

    return SuccessEnvelope(statusCode=200, data=ValidateOtpResponse(success=result.success))


@router.post(
    "/phone/send",
    response_model=SuccessEnvelope[SendPhoneOtpResponse],
    status_code=status.HTTP_200_OK,
    summary="Send phone verification OTP",
)
async def send_phone_verification_otp(
    identity: str = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
    use_case=Depends(get_generate_otp_use_case),
):
    if not settings.WHATSAPP_ENABLED or not settings.WHATSAPP_OTP_ENABLED:
        raise AppException(
            code="WHATSAPP_OTP_DISABLED",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp phone verification is not enabled yet.",
        )

    if (
        not settings.WHATSAPP_ACCESS_TOKEN
        or not settings.WHATSAPP_PHONE_NUMBER_ID
        or not settings.WHATSAPP_OTP_TEMPLATE_NAME.strip()
    ):
        raise AppException(
            code="WHATSAPP_OTP_NOT_CONFIGURED",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WhatsApp Authentication Template configuration is incomplete.",
        )

    result = await db.execute(
        select(UserModel).where(UserModel.uuid == UUID(identity))
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise AppException(code="USER_NOT_FOUND", status_code=404, detail="User account not found.")

    if not user.phone_number:
        raise AppException(code="PHONE_NUMBER_MISSING", status_code=400, detail="Phone number is missing.")

    if not user.whatsapp_opt_in:
        raise AppException(
            code="WHATSAPP_CONSENT_REQUIRED",
            status_code=403,
            detail="WhatsApp consent is required before requesting an OTP.",
        )

    if user.phone_number_verified is True:
        raise AppException(
            code="PHONE_ALREADY_VERIFIED",
            status_code=409,
            detail="This phone number is already verified.",
        )

    try:
        otp_result = await use_case.execute(
            GenerateOtpCommand(user_uuid=identity, otp_type=OtpType.PHONE_VERIFY)
        )
        await db.commit()
    except Exception:
        await db.rollback()
        raise

    delivery = await send_whatsapp_otp(user.phone_number, otp_result.code)

    if not delivery.delivered:
        raise AppException(
            code="WHATSAPP_OTP_DELIVERY_FAILED",
            status_code=502,
            detail="WhatsApp OTP delivery failed. Please try again later.",
        )

    return SuccessEnvelope(
        statusCode=200,
        data=SendPhoneOtpResponse(
            success=True,
            message="Phone verification OTP sent.",
            expires_at=otp_result.expires_at,
        ),
    )


@router.post(
    "/phone/verify",
    response_model=SuccessEnvelope[VerifyPhoneOtpResponse],
    status_code=status.HTTP_200_OK,
    summary="Verify the authenticated user's phone number",
)
async def verify_phone_number(
    request: VerifyPhoneOtpRequest,
    identity: str = Depends(require_authenticated),
    db: AsyncSession = Depends(get_db),
    use_case: ValidateOtpUseCase = Depends(get_validate_otp_use_case),
):
    result = await db.execute(
        select(UserModel).where(UserModel.uuid == UUID(identity))
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise AppException(code="USER_NOT_FOUND", status_code=404, detail="User account not found.")

    if user.phone_number_verified is True:
        return SuccessEnvelope(
            statusCode=200,
            data=VerifyPhoneOtpResponse(success=True, phone_number_verified=True),
        )

    try:
        await use_case.execute(
            ValidateOtpCommand(
                user_uuid=identity,
                otp_type=OtpType.PHONE_VERIFY,
                code=request.code,
            )
        )
        user.phone_number_verified = True
        await db.commit()
    except (InvalidOtpError, OtpExpiredError, OtpAlreadyUsedError) as exc:
        await db.rollback()
        raise _map_otp_error(exc) from exc
    except Exception:
        await db.rollback()
        raise

    return SuccessEnvelope(
        statusCode=200,
        data=VerifyPhoneOtpResponse(success=True, phone_number_verified=True),
    )
