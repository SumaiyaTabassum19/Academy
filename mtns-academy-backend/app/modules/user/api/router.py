import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_permission, require_authenticated_user
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.database import get_db
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.core.settings import settings
from app.core.email import send_otp_email
from app.core.sms import get_sms_provider
from app.modules.notification.infrastructure.senders.whatsapp_otp import send_whatsapp_otp
from app.modules.otp.api.dependencies import get_generate_otp_use_case
from app.modules.otp.cqrs.command import GenerateOtpCommand
from app.modules.otp.domain.value_objects import OTP_EXPIRY_SECONDS, OtpType
from app.modules.otp.use_cases.generate_otp import GenerateOtpUseCase

from app.modules.user.api.dependencies import (
    get_delete_use_case,
    get_list_users_use_case,
    get_prune_use_case,
    get_register_use_case,
    get_restore_user_use_case,
    get_update_status_use_case,
    get_user_query_use_case,
)
from app.modules.user.api.schemas import RegisterRequest, UpdateUserStatusRequest, UserListResponse, UserResponse, WhatsAppConsentUpdate
from app.modules.user.cqrs.command import (
    DeleteUserCommand,
    PruneUserCommand,
    RegisterUserCommand,
    RestoreUserByUuidCommand,
    UpdateUserStatusCommand,
)
from app.modules.user.cqrs.query import GetUserByEmailQuery, GetUserByUsernameQuery, GetUserByUuidQuery, ListUsersQuery
from app.modules.user.domain.entities import UserStatus
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.user.domain.exception import (
    CannotUpdateToInactiveError,
    InvalidPhoneNumberError,
    PasswordsDoNotMatchError,
    UserAlreadyExistsError,
    UserNotDeletedError,
    UserNotFoundError,
    WeakPasswordError,
)
from app.modules.user.use_cases.delete_user import DeleteUserUseCase
from app.modules.user.use_cases.get_user import GetUserUseCase
from app.modules.user.use_cases.list_users import ListUsersUseCase
from app.modules.user.use_cases.prune_user import PruneUserUseCase
from app.modules.user.use_cases.register_user import RegisterUserUseCase
from app.modules.user.use_cases.restore_user import RestoreUserUseCase
from app.modules.user.use_cases.update_user_status import UpdateUserStatusUseCase

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"], route_class=CleanRoute)


@router.get("/me/whatsapp-consent", response_model=SuccessEnvelope[dict])
async def get_my_whatsapp_consent(
    current_user=Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the authenticated user's WhatsApp notification consent."""
    user = await db.get(UserModel, current_user.id)
    if user is None:
        raise AppException(code="USER_NOT_FOUND", status_code=404, detail="User not found")
    return SuccessEnvelope(
        statusCode=200,
        data={"whatsapp_opt_in": bool(user.whatsapp_opt_in)},
    )


@router.patch("/me/whatsapp-consent", response_model=SuccessEnvelope[dict])
async def update_my_whatsapp_consent(
    request: WhatsAppConsentUpdate,
    current_user=Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Allow an authenticated user to explicitly opt in or out."""
    user = await db.get(UserModel, current_user.id)
    if user is None:
        raise AppException(code="USER_NOT_FOUND", status_code=404, detail="User not found")

    user.whatsapp_opt_in = request.opt_in
    await db.flush()

    return SuccessEnvelope(
        statusCode=200,
        data={"whatsapp_opt_in": bool(user.whatsapp_opt_in)},
    )



# Maps domain exceptions to machine-readable error codes and HTTP statuses.
# Used by _map_error() to convert domain exceptions to AppException.
DOMAIN_TO_APP = {
    UserAlreadyExistsError: ("USER_ALREADY_EXISTS", 409),
    UserNotFoundError: ("USER_NOT_FOUND", 404),
    PasswordsDoNotMatchError: ("PASSWORDS_DO_NOT_MATCH", 422),
    WeakPasswordError: ("WEAK_PASSWORD", 422),
    InvalidPhoneNumberError: ("INVALID_PHONE_NUMBER", 422),
    CannotUpdateToInactiveError: ("CANNOT_UPDATE_TO_INACTIVE", 422),
    UserNotDeletedError: ("USER_NOT_DELETED", 422),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


@router.post(
    "/register",
    dependencies=[
        Depends(rate_limit(settings.REGISTER_RATE_LIMIT, settings.REGISTER_RATE_WINDOW_SECONDS, scope="register"))
    ],
    response_model=SuccessEnvelope[UserResponse],
    status_code=201,
    responses={
        409: {"model": ErrorEnvelope, "description": "Email already taken"},
        422: {"model": ErrorEnvelope, "description": "Validation error (password, phone, or passwords don't match)"},
        429: {"model": ErrorEnvelope, "description": "Too many registration attempts"},
    },
    summary="Register a new user",
)
async def register(
    request: RegisterRequest,
    use_case: RegisterUserUseCase = Depends(get_register_use_case),
    db: AsyncSession = Depends(get_db),
    otp_use_case: GenerateOtpUseCase = Depends(get_generate_otp_use_case),
):
    """Create a new user account.

    Validates the email, checks for duplicates, hashes the password
    with Argon2id, persists the user, and publishes a UserRegisteredEvent.
    """
    command = RegisterUserCommand(
        email=request.email,
        password=request.password,
        password2=request.password2,
        username=request.username,
        phone_number=request.phone_number,
        first_name=request.first_name,
        last_name=request.last_name,
        whatsapp_opt_in=request.whatsapp_opt_in,
    )
    try:
        result = await use_case.execute(command)
    except (UserAlreadyExistsError, PasswordsDoNotMatchError, WeakPasswordError, InvalidPhoneNumberError) as e:
        raise _map_error(e) from e

    # Persist the account before generating its verification OTP.
    await db.commit()

    delivery = {
        "email": "failed",
        "whatsapp": "not_requested" if not request.whatsapp_opt_in else "failed",
        "sms": "not_attempted",
        "any_delivered": False,
    }

    try:
        # Generate exactly one OTP. Every delivery channel receives this same code.
        otp_result = await otp_use_case.execute(
            GenerateOtpCommand(
                user_uuid=result.user.uuid,
                otp_type=OtpType.EMAIL_VERIFY,
            )
        )
        await db.commit()
    except Exception:
        logger.exception("Registration OTP generation failed for %s", result.user.email.value)
        response = UserResponse.from_entity(result.user)
        response.verification_delivery = delivery
        return SuccessEnvelope(statusCode=201, data=response)

    expiry_minutes = OTP_EXPIRY_SECONDS[OtpType.EMAIL_VERIFY] // 60

    # Email is an independent delivery channel.
    try:
        email_sent = await send_otp_email(
            to_email=result.user.email.value,
            code=otp_result.code,
            expiry_minutes=expiry_minutes,
        )
        delivery["email"] = "sent" if email_sent else "failed"
    except Exception:
        logger.exception("Registration email OTP delivery failed for %s", result.user.email.value)
        delivery["email"] = "failed"

    # WhatsApp is attempted only with explicit consent. A failed or skipped
    # WhatsApp attempt falls back to SMS using the exact same OTP.
    whatsapp_sent = False
    if request.whatsapp_opt_in:
        try:
            wa_result = await send_whatsapp_otp(result.user.phone_number.value, otp_result.code)
            whatsapp_sent = wa_result.delivered and not wa_result.detail.startswith("skipped:")
            delivery["whatsapp"] = "sent" if whatsapp_sent else "failed"
            if not whatsapp_sent:
                logger.warning("Registration WhatsApp OTP unavailable: %s", wa_result.detail)
        except Exception:
            logger.exception("Registration WhatsApp OTP failed for %s", result.user.uuid)
            delivery["whatsapp"] = "failed"
    else:
        delivery["whatsapp"] = "not_requested"

    if not whatsapp_sent:
        sms_message = (
            f"MTNS Academy verification code: {otp_result.code}. "
            f"It expires in {expiry_minutes} minutes."
        )
        try:
            sms_sent = await get_sms_provider().send(
                result.user.phone_number.value,
                sms_message,
            )
            delivery["sms"] = "sent" if sms_sent else "failed"
        except Exception:
            logger.exception("Registration SMS OTP failed for %s", result.user.uuid)
            delivery["sms"] = "failed"
    else:
        delivery["sms"] = "not_needed"

    delivery["any_delivered"] = any(
        delivery[channel] == "sent" for channel in ("email", "whatsapp", "sms")
    )
    response = UserResponse.from_entity(result.user)
    response.verification_delivery = delivery
    if not delivery["any_delivered"]:
        logger.error("No registration OTP channel reported success for %s", result.user.uuid)

    return SuccessEnvelope(statusCode=201, data=response)


@router.patch(
    "/{uuid}/status",
    dependencies=[Depends(require_permission("user:update"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "User not found"},
        422: {"model": ErrorEnvelope, "description": "Cannot set inactive status"},
    },
    summary="Update user status",
)
async def update_status(
    uuid: str, request: UpdateUserStatusRequest, use_case: UpdateUserStatusUseCase = Depends(get_update_status_use_case)
):
    """Update a user's account status.

    Allowed transitions: any valid status except **inactive**.
    Use the DELETE endpoint to deactivate a user.
    """
    command = UpdateUserStatusCommand(uuid=uuid, new_status=request.status.value)
    try:
        result = await use_case.execute(command)
    except (UserNotFoundError, CannotUpdateToInactiveError) as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(result.user))


@router.delete(
    "/{uuid}",
    dependencies=[Depends(require_permission("user:delete"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={404: {"model": ErrorEnvelope, "description": "User not found"}},
    summary="Soft delete a user",
)
async def delete_user(uuid: str, use_case: DeleteUserUseCase = Depends(get_delete_use_case)):
    """Soft-delete a user by setting their status to **inactive**
    and recording the deletion timestamp in `deleted_at`.
    """
    command = DeleteUserCommand(uuid=uuid)
    try:
        result = await use_case.execute(command)
    except UserNotFoundError as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(result.user))


@router.delete(
    "/{uuid}/prune",
    dependencies=[Depends(require_permission("user:prune"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={404: {"model": ErrorEnvelope, "description": "User not found"}},
    summary="Permanently delete a user",
)
async def prune_user(uuid: str, use_case: PruneUserUseCase = Depends(get_prune_use_case)):
    """Permanently remove a user from the database.

    This action cannot be undone. Use the soft-delete endpoint
    for reversible deletions.
    """
    command = PruneUserCommand(uuid=uuid)
    try:
        result = await use_case.execute(command)
    except UserNotFoundError as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(result.user))


@router.get(
    "/by-uuid/{uuid}",
    dependencies=[Depends(require_permission("user:read"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={404: {"model": ErrorEnvelope, "description": "User not found"}},
    summary="Get user by UUID",
)
async def get_by_uuid(uuid: str, use_case: GetUserUseCase = Depends(get_user_query_use_case)):
    """Look up a user by their UUID v7 identifier."""
    command = GetUserByUuidQuery(uuid=uuid)
    try:
        user = await use_case.by_uuid(command)
    except UserNotFoundError as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(user))


@router.get(
    "/by-username/{username}",
    dependencies=[Depends(require_permission("user:read"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={404: {"model": ErrorEnvelope, "description": "User not found"}},
    summary="Get user by username",
)
async def get_by_username(username: str, use_case: GetUserUseCase = Depends(get_user_query_use_case)):
    """Look up a user by their unique username."""
    command = GetUserByUsernameQuery(username=username)
    try:
        user = await use_case.by_username(command)
    except UserNotFoundError as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(user))


@router.get(
    "/by-email/{email}",
    dependencies=[Depends(require_permission("user:read"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={404: {"model": ErrorEnvelope, "description": "User not found"}},
    summary="Get user by email",
)
async def get_by_email(email: str, use_case: GetUserUseCase = Depends(get_user_query_use_case)):
    """Look up a user by their email address."""
    command = GetUserByEmailQuery(email=email)
    try:
        user = await use_case.by_email(command)
    except UserNotFoundError as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(user))


@router.patch(
    "/by-uuid/{uuid}/restore",
    dependencies=[Depends(require_permission("user:update"))],
    response_model=SuccessEnvelope[UserResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "User not found"},
        422: {"model": ErrorEnvelope, "description": "User was not deleted"},
    },
    summary="Restore a soft-deleted user",
)
async def restore_user(uuid: str, use_case: RestoreUserUseCase = Depends(get_restore_user_use_case)):
    """Restore a soft-deleted user by their UUID.

    Clears the `deleted_at` timestamp and resets the status
    to `pending_verification`.
    """
    command = RestoreUserByUuidCommand(uuid=uuid)
    try:
        result = await use_case.execute(command)
    except (UserNotFoundError, UserNotDeletedError) as e:
        raise _map_error(e) from e

    return SuccessEnvelope(statusCode=200, data=UserResponse.from_entity(result.user))


@router.get(
    "",
    dependencies=[Depends(require_permission("user:list"))],
    response_model=SuccessEnvelope[UserListResponse],
    summary="List all users",
)
async def list_users(
    status: UserStatus | None = Query(default=None, description="Filter by status."),
    include_deleted: bool = Query(default=False, description="Include soft-deleted users in the results."),
    offset: int = Query(default=0, ge=0, description="Number of records to skip for pagination."),
    limit: int = Query(
        default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE, description="Maximum number of records to return."
    ),
    use_case: ListUsersUseCase = Depends(get_list_users_use_case),
):
    """Retrieve a paginated list of users.

    Supports optional filtering by status and soft-deleted state.
    Excludes soft-deleted users by default.
    """
    command = ListUsersQuery(
        status=status.value if status else None,
        include_deleted=include_deleted,
        pagination=PaginationParams(offset=offset, limit=limit),
    )
    result = await use_case.execute(command)

    return SuccessEnvelope(
        statusCode=200,
        data=UserListResponse(
            items=[UserResponse.from_entity(u) for u in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


