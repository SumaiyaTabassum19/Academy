from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials

from app.core.exceptions import AppException
from app.core.ratelimit import rate_limit
from app.core.request_context import device_from_request
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.core.settings import settings
from app.modules.auth.api.dependencies import (
    get_activate_account_use_case,
    get_login_use_case,
    get_logout_use_case,
    get_profile_use_case,
    get_update_profile_use_case,
    get_refresh_use_case,
    get_request_login_otp_use_case,
    get_send_activation_otp_use_case,
    get_set_two_factor_use_case,
    get_verify_login_otp_use_case,
    get_verify_two_factor_use_case,
    require_authenticated,
    security,
    get_rbac_repo,
    require_authenticated_user,
)
from app.modules.auth.api.schemas import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RequestLoginOtpRequest,
    SendActivationOtpResponse,
    SetTwoFactorRequest,
    SetTwoFactorResponse,
    TokenResponse,
    UserProfileResponse,
    UpdateProfileRequest,
    VerifyEmailCodeRequest,
    CurrentUserRolesResponse,
    CurrentUserPermissionsResponse,
)
from app.modules.auth.cqrs.command import (
    ActivateAccountCommand,
    LoginCommand,
    LogoutCommand,
    RefreshTokenCommand,
    RequestLoginOtpCommand,
    SendActivationOtpCommand,
    SetTwoFactorCommand,
    VerifyLoginOtpCommand,
    VerifyTwoFactorCommand,
)
from app.modules.auth.cqrs.query import GetProfileQuery
from app.modules.auth.domain.exception import AUTH_EXCEPTIONS, AuthenticationError
from app.modules.auth.use_cases.activate_account import ActivateAccountUseCase
from app.modules.auth.use_cases.login import LoginUseCase
from app.modules.auth.use_cases.logout import LogoutUseCase
from app.modules.auth.use_cases.profile import GetProfileUseCase
from app.modules.auth.use_cases.update_profile import (
    UpdateProfileUseCase,
    PhoneNumberAlreadyInUseError,
)
from app.modules.auth.use_cases.refresh import RefreshTokenUseCase
from app.modules.auth.use_cases.request_login_otp import RequestLoginOtpUseCase
from app.modules.auth.use_cases.send_activation_otp import SendActivationOtpUseCase
from app.modules.auth.use_cases.set_two_factor import SetTwoFactorUseCase
from app.modules.auth.use_cases.verify_login_otp import VerifyEmailOtpLoginUseCase
from app.modules.otp.domain.exceptions import InvalidOtpError, OtpAlreadyUsedError, OtpExpiredError
from app.modules.rbac.domain.interfaces import IRbacRepository

router = APIRouter(prefix="/auth", tags=["auth"], route_class=CleanRoute)


def _map_auth_error(exc: AuthenticationError) -> AppException:
    """Convert a domain exception into an ``AppException`` with a machine-readable code.

    Args:
        exc: The domain exception raised during authentication.

    Returns:
        An ``AppException`` with the appropriate HTTP status and error code.
    """
    exc_class = type(exc)
    if exc_class in AUTH_EXCEPTIONS:
        code, status = AUTH_EXCEPTIONS[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="AUTH_ERROR", status_code=401, detail=str(exc))


@router.post(
    "/login",
    dependencies=[
        Depends(rate_limit(settings.OTP_VERIFY_RATE_LIMIT, settings.OTP_VERIFY_RATE_WINDOW_SECONDS, "login"))
    ],
    response_model=SuccessEnvelope[LoginResponse],
    status_code=200,
    responses={
        401: {"model": ErrorEnvelope, "description": "Invalid credentials"},
        403: {"model": ErrorEnvelope, "description": "Account suspended"},
    },
    summary="Authenticate and receive JWT tokens",
)
async def login(request: LoginRequest, http_request: Request, use_case: LoginUseCase = Depends(get_login_use_case)):
    """Authenticate a user with email and password.

    Returns tokens directly, unless the account has two-factor enabled — in
    which case a code is emailed and ``two_factor_required`` is returned with
    no tokens.
    """
    command = LoginCommand(email=request.email, password=request.password, device=device_from_request(http_request))
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    if result.tokens is None:
        return SuccessEnvelope(statusCode=200, data=LoginResponse(two_factor_required=True))

    return SuccessEnvelope(
        statusCode=200,
        data=LoginResponse(
            access_token=result.tokens.access_token,
            refresh_token=result.tokens.refresh_token,
            token_type=result.tokens.token_type,
        ),
    )


@router.post(
    "/refresh",
    response_model=SuccessEnvelope[TokenResponse],
    responses={401: {"model": ErrorEnvelope, "description": "Invalid or expired refresh token"}},
    summary="Obtain a new access token using a refresh token",
)
async def refresh(request: RefreshRequest, use_case: RefreshTokenUseCase = Depends(get_refresh_use_case)):
    """Exchange a valid refresh token for a new token pair.

    The old refresh token is blacklisted immediately (rotation) so it
    cannot be reused. Both tokens are returned with fresh lifetimes.
    """
    command = RefreshTokenCommand(refresh_token=request.refresh_token)
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    return SuccessEnvelope(
        statusCode=200, data=TokenResponse(access_token=result.access_token, refresh_token=result.refresh_token)
    )


@router.post(
    "/logout",
    status_code=200,
    response_model=SuccessEnvelope[dict],
    responses={401: {"model": ErrorEnvelope, "description": "Invalid token"}},
    summary="Revoke tokens",
)
async def logout(
    request: LogoutRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    use_case: LogoutUseCase = Depends(get_logout_use_case),
):
    """Revoke both the refresh token and the current access token.

    The refresh token (from the request body) and the access token
    (from the ``Authorization`` header) are both required and blacklisted
    for the remainder of their natural lifetimes.
    """
    command = LogoutCommand(refresh_token=request.refresh_token, access_token=credentials.credentials)
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    return SuccessEnvelope(statusCode=200, data={"message": result.message})


@router.get(
    "/profile",
    response_model=SuccessEnvelope[UserProfileResponse],
    responses={401: {"model": ErrorEnvelope, "description": "Missing, expired, or invalid access token"}},
    summary="Get the authenticated user's profile",
)
async def profile(
    identity: str = Depends(require_authenticated), use_case: GetProfileUseCase = Depends(get_profile_use_case)
):
    """Return the authenticated user's profile details.

    Requires a valid **access token** in the ``Authorization`` header.
    Results are cached in Redis for 5 minutes to accelerate repeated
    profile fetches.
    """
    query = GetProfileQuery(user_uuid=identity)
    result = await use_case.execute(query)
    return SuccessEnvelope(statusCode=200, data=UserProfileResponse.from_entity(result.user))

@router.patch(
    "/profile",
    response_model=SuccessEnvelope[UserProfileResponse],
    summary="Update the authenticated user's editable profile fields",
)
async def update_profile(
    request: UpdateProfileRequest,
    user=Depends(require_authenticated_user),
    use_case: UpdateProfileUseCase = Depends(get_update_profile_use_case),
):
    try:
        updated = await use_case.execute(user, request.model_dump(exclude_unset=True))
    except PhoneNumberAlreadyInUseError as exc:
        raise AppException(
            code="PHONE_NUMBER_IN_USE",
            status_code=409,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise AppException(
            code="PROFILE_UPDATE_INVALID",
            status_code=422,
            detail=str(exc),
        ) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=UserProfileResponse.from_entity(updated),
    )


@router.get(
    "/me/roles",
    response_model=SuccessEnvelope[CurrentUserRolesResponse],
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid access token"},
    },
    summary="Get the authenticated user's roles",
)
async def get_my_roles(
    user=Depends(require_authenticated_user),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    """Return only the role names belonging to the authenticated user."""

    assert user.id is not None

    roles = await rbac_repo.get_user_roles(user.id)

    return SuccessEnvelope(
        statusCode=200,
        data=CurrentUserRolesResponse(
            roles=[role.name for role in roles],
        ),
    )

@router.get(
    "/me/permissions",
    response_model=SuccessEnvelope[CurrentUserPermissionsResponse],
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid access token"},
    },
    summary="Get the authenticated user's permissions",
)
async def get_my_permissions(
    user=Depends(require_authenticated_user),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    """Return the authenticated user's own permission names and superuser status."""

    assert user.id is not None

    permissions = await rbac_repo.get_user_permissions(user.id)

    return SuccessEnvelope(
        statusCode=200,
        data=CurrentUserPermissionsResponse(
            permissions=[permission.name for permission in permissions],
            is_superuser=user.is_superuser,
        ),
    )

@router.post(
    "/activate/send-otp",
    response_model=SuccessEnvelope[SendActivationOtpResponse],
    status_code=200,
    responses={
        401: {"model": ErrorEnvelope, "description": "Invalid or missing access token"},
        409: {"model": ErrorEnvelope, "description": "Account is already active"},
    },
    summary="Send an account activation OTP to the user's email",
)
async def send_activation_otp(
    identity: str = Depends(require_authenticated),
    use_case: SendActivationOtpUseCase = Depends(get_send_activation_otp_use_case),
):
    command = SendActivationOtpCommand(user_uuid=identity)
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    return SuccessEnvelope(statusCode=200, data=SendActivationOtpResponse(message=result.message))


@router.post(
    "/activate/verify",
    dependencies=[
        Depends(rate_limit(settings.OTP_VERIFY_RATE_LIMIT, settings.OTP_VERIFY_RATE_WINDOW_SECONDS, "activate_verify"))
    ],
    response_model=SuccessEnvelope[LoginResponse],
    status_code=200,
    responses={
        401: {"model": ErrorEnvelope, "description": "Invalid, expired, or already-used OTP"},
        409: {"model": ErrorEnvelope, "description": "Account is already active"},
    },
    summary="Verify activation OTP and activate the account",
)
async def activate_account(
    request: VerifyEmailCodeRequest,
    http_request: Request,
    use_case: ActivateAccountUseCase = Depends(get_activate_account_use_case),
):
    """Verify the activation code, activate the account, and sign the user in.

    Deliberately unauthenticated: a new user has no token yet, and the emailed
    code is itself the proof of identity.
    """
    command = ActivateAccountCommand(email=request.email, code=request.code, device=device_from_request(http_request))
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e
    except (InvalidOtpError, OtpExpiredError, OtpAlreadyUsedError) as e:
        otp_map = {
            InvalidOtpError: ("INVALID_OTP", 401),
            OtpExpiredError: ("OTP_EXPIRED", 401),
            OtpAlreadyUsedError: ("OTP_ALREADY_USED", 401),
        }
        code, status_code = otp_map[type(e)]
        raise AppException(code=code, status_code=status_code, detail=str(e)) from e

    return SuccessEnvelope(
        statusCode=200,
        data=LoginResponse(
            access_token=result.tokens.access_token,
            refresh_token=result.tokens.refresh_token,
            token_type=result.tokens.token_type,
        ),
    )


@router.post(
    "/login/otp/request",
    dependencies=[
        Depends(
            rate_limit(settings.OTP_REQUEST_RATE_LIMIT, settings.OTP_REQUEST_RATE_WINDOW_SECONDS, "login_otp_request")
        )
    ],
    response_model=SuccessEnvelope[MessageResponse],
    status_code=200,
    responses={429: {"model": ErrorEnvelope, "description": "Too many requests"}},
    summary="Email a passwordless sign-in code",
)
async def request_login_otp(
    request: RequestLoginOtpRequest, use_case: RequestLoginOtpUseCase = Depends(get_request_login_otp_use_case)
):
    """Send a one-time sign-in code.

    Always reports success, whether or not the address is registered, so this
    cannot be used to discover which accounts exist.
    """
    result = await use_case.execute(RequestLoginOtpCommand(email=request.email))
    return SuccessEnvelope(statusCode=200, data=MessageResponse(message=result.message))


@router.post(
    "/login/otp/verify",
    dependencies=[
        Depends(rate_limit(settings.OTP_VERIFY_RATE_LIMIT, settings.OTP_VERIFY_RATE_WINDOW_SECONDS, "login_otp_verify"))
    ],
    response_model=SuccessEnvelope[TokenResponse],
    status_code=200,
    responses={
        401: {"model": ErrorEnvelope, "description": "Invalid or expired code"},
        403: {"model": ErrorEnvelope, "description": "Account suspended"},
        429: {"model": ErrorEnvelope, "description": "Too many attempts"},
    },
    summary="Exchange a passwordless sign-in code for tokens",
)
async def verify_login_otp(
    request: VerifyEmailCodeRequest,
    http_request: Request,
    use_case: VerifyEmailOtpLoginUseCase = Depends(get_verify_login_otp_use_case),
):
    command = VerifyLoginOtpCommand(email=request.email, code=request.code, device=device_from_request(http_request))
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    return SuccessEnvelope(
        statusCode=200, data=TokenResponse(access_token=result.access_token, refresh_token=result.refresh_token)
    )


@router.post(
    "/2fa/verify",
    dependencies=[
        Depends(
            rate_limit(settings.OTP_VERIFY_RATE_LIMIT, settings.OTP_VERIFY_RATE_WINDOW_SECONDS, "two_factor_verify")
        )
    ],
    response_model=SuccessEnvelope[TokenResponse],
    status_code=200,
    responses={
        401: {"model": ErrorEnvelope, "description": "Invalid or expired code"},
        429: {"model": ErrorEnvelope, "description": "Too many attempts"},
    },
    summary="Complete a two-factor sign-in",
)
async def verify_two_factor(
    request: VerifyEmailCodeRequest,
    http_request: Request,
    use_case: VerifyEmailOtpLoginUseCase = Depends(get_verify_two_factor_use_case),
):
    """Second step of a password sign-in for accounts with two-factor enabled."""
    command = VerifyTwoFactorCommand(email=request.email, code=request.code, device=device_from_request(http_request))
    try:
        result = await use_case.execute(command)
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    return SuccessEnvelope(
        statusCode=200, data=TokenResponse(access_token=result.access_token, refresh_token=result.refresh_token)
    )


@router.put(
    "/2fa",
    response_model=SuccessEnvelope[SetTwoFactorResponse],
    status_code=200,
    responses={401: {"model": ErrorEnvelope, "description": "Missing or invalid access token"}},
    summary="Turn email two-factor on or off",
)
async def set_two_factor(
    request: SetTwoFactorRequest,
    identity: str = Depends(require_authenticated),
    use_case: SetTwoFactorUseCase = Depends(get_set_two_factor_use_case),
):
    try:
        result = await use_case.execute(SetTwoFactorCommand(user_uuid=identity, enabled=request.enabled))
    except AuthenticationError as e:
        raise _map_auth_error(e) from e

    return SuccessEnvelope(statusCode=200, data=SetTwoFactorResponse(two_factor_enabled=result.two_factor_enabled))
