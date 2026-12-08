from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.database import get_db
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.auth.api.dependencies import get_rbac_repo, require_permission, require_authenticated_user
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.counseling.api.dependencies import (
    get_apply_to_slot_use_case,
    get_approve_booking_use_case,
    get_cancel_booking_use_case,
    get_cancel_slot_use_case,
    get_create_slot_use_case,
    get_get_slot_use_case,
    get_list_bookings_use_case,
    get_list_own_bookings_use_case,
    get_list_slots_use_case,
    get_reject_booking_use_case,
)
from app.modules.counseling.api.schemas import (
    CounselingPackageCreateRequest,
    CounselingPackageUpdateRequest,
    CounselingPackageResponse,
    ApplyToSlotRequest,
    BookingListResponse,
    BookingDetailResponse,
    BookingResponse,
    CounselingBookingMessageCreate,
    CounselingBookingMessageResponse,
    CreateSlotRequest,
    CounselingSlotUpdateRequest,
    SlotListResponse,
    SlotResponse,
)
from app.modules.counseling.cqrs.command import (
    ApplyToSlotCommand,
    ApproveBookingCommand,
    CancelBookingCommand,
    CancelSlotCommand,
    CreateSlotCommand,
    RejectBookingCommand,
)
from app.modules.counseling.cqrs.query import (
    GetSlotByUuidQuery,
    ListBookingsQuery,
    ListOwnBookingsQuery,
    ListSlotsQuery,
)
from app.modules.counseling.domain.entities import BookingStatus, SlotStatus
from app.modules.counseling.infrastructure.persistence.models import (
    CounselingPackageModel,
    CounselingSlotModel,
    CounselingBookingModel,
    CounselingBookingMessageModel,
)
from app.modules.rbac.infrastructure.persistence.models import UserRoleModel, RoleModel
from app.modules.notification.domain.entities import NotificationChannel
from app.modules.notification.infrastructure.event_handlers import _queue_and_send
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.consultancy.infrastructure.persistence.models import InstructorProfileModel
from app.modules.payment.infrastructure.persistence.models import PaymentModel
from app.modules.counseling.domain.exceptions import (
    BookingNotFoundError,
    InvalidBookingStatusTransitionError,
    InvalidSlotStatusTransitionError,
    InvalidSlotTimeError,
    NotBookingOwnerError,
    NotSlotOwnerError,
    SelfBookingNotAllowedError,
    SlotNotAvailableError,
    SlotNotFoundError,
    SlotOverlapError,
)
from app.modules.counseling.use_cases.apply_to_slot import ApplyToSlotUseCase
from app.modules.counseling.use_cases.approve_booking import ApproveBookingUseCase
from app.modules.counseling.use_cases.cancel_booking import CancelBookingUseCase
from app.modules.counseling.use_cases.cancel_slot import CancelSlotUseCase
from app.modules.counseling.use_cases.create_slot import CreateSlotUseCase
from app.modules.counseling.use_cases.get_slot import GetSlotUseCase
from app.modules.counseling.use_cases.list_bookings import ListBookingsUseCase
from app.modules.counseling.use_cases.list_own_bookings import ListOwnBookingsUseCase
from app.modules.counseling.use_cases.list_slots import ListSlotsUseCase
from app.modules.counseling.use_cases.reject_booking import RejectBookingUseCase
from app.modules.user.domain.entities import User

router = APIRouter(prefix="/counseling", tags=["counseling"], route_class=CleanRoute)


def _package_response(package: CounselingPackageModel) -> CounselingPackageResponse:
    return CounselingPackageResponse(
        id=package.id,
        uuid=str(package.uuid),
        name=package.name,
        description=package.description,
        duration_minutes=package.duration_minutes,
        price=package.price,
        currency=package.currency,
        is_active=package.is_active,
        created_by=package.created_by,
        created_at=package.created_at,
        updated_at=package.updated_at,
    )

async def _is_package_admin(
    user: User,
    rbac_repo: IRbacRepository,
) -> bool:
    if user.is_superuser:
        return True

    if user.id is None:
        return False

    roles = await rbac_repo.get_user_roles(user.id)
    role_names = {role.name for role in roles}
    return "admin" in role_names or "superadmin" in role_names


async def _ensure_package_manage_access(
    package: CounselingPackageModel,
    user: User,
    rbac_repo: IRbacRepository,
) -> None:
    if await _is_package_admin(user, rbac_repo):
        return

    if user.id is None or package.created_by != user.id:
        raise AppException(
            code="PACKAGE_ACCESS_DENIED",
            status_code=403,
            detail="You can manage only your own counseling packages.",
        )


@router.get(
    "/packages",
    response_model=SuccessEnvelope[list[CounselingPackageResponse]],
    summary="List active counseling packages",
)
async def list_counseling_packages(
    _current_user: User = Depends(require_permission("counseling_package:list")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.scalars(
        select(CounselingPackageModel)
        .where(
            CounselingPackageModel.is_active.is_(True),
            CounselingPackageModel.deleted_at.is_(None),
        )
        .order_by(CounselingPackageModel.duration_minutes.asc(), CounselingPackageModel.price.asc())
    )
    return SuccessEnvelope(
        statusCode=200,
        data=[_package_response(package) for package in result.all()],
    )


@router.get(
    "/packages/manage",
    response_model=SuccessEnvelope[list[CounselingPackageResponse]],
    summary="List all counseling packages for administrators",
)
async def manage_counseling_packages(
    current_user: User = Depends(require_permission("counseling_package:manage")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    statement = select(CounselingPackageModel).where(
        CounselingPackageModel.deleted_at.is_(None)
    )

    if not await _is_package_admin(current_user, rbac_repo):
        statement = statement.where(
            CounselingPackageModel.created_by == current_user.id
        )

    result = await db.scalars(
        statement.order_by(CounselingPackageModel.created_at.desc())
    )
    return SuccessEnvelope(
        statusCode=200,
        data=[_package_response(package) for package in result.all()],
    )


@router.post(
    "/packages",
    response_model=SuccessEnvelope[CounselingPackageResponse],
    status_code=201,
    summary="Create a counseling package",
)
async def create_counseling_package(
    request: CounselingPackageCreateRequest,
    current_user: User = Depends(require_permission("counseling_package:manage")),
    db: AsyncSession = Depends(get_db),
):
    name = request.name.strip()
    if not name:
        raise AppException(code="INVALID_PACKAGE_NAME", status_code=422, detail="Package name is required.")

    existing = await db.scalar(
        select(CounselingPackageModel).where(CounselingPackageModel.name == name)
    )
    if existing:
        raise AppException(code="PACKAGE_NAME_EXISTS", status_code=409, detail="A package with this name already exists.")

    package = CounselingPackageModel(
        name=name,
        description=request.description,
        duration_minutes=request.duration_minutes,
        price=request.price,
        currency=request.currency.upper(),
        is_active=True,
        created_by=current_user.id,
    )
    db.add(package)
    await db.flush()
    await db.refresh(package)

    return SuccessEnvelope(statusCode=201, data=_package_response(package))


@router.patch(
    "/packages/{package_id}",
    response_model=SuccessEnvelope[CounselingPackageResponse],
    summary="Update or deactivate a counseling package",
)
async def update_counseling_package(
    package_id: int,
    request: CounselingPackageUpdateRequest,
    current_user: User = Depends(require_permission("counseling_package:manage")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    package = await db.scalar(
        select(CounselingPackageModel).where(
            CounselingPackageModel.id == package_id,
            CounselingPackageModel.deleted_at.is_(None),
        )
    )
    if package is None:
        raise AppException(code="PACKAGE_NOT_FOUND", status_code=404, detail="Counseling package not found.")

    await _ensure_package_manage_access(package, current_user, rbac_repo)

    changes = request.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code="EMPTY_PACKAGE_UPDATE", status_code=422, detail="At least one field must be provided.")

    for required_field in ("name", "duration_minutes", "price", "currency"):
        if required_field in changes and changes[required_field] is None:
            raise AppException(
                code="INVALID_PACKAGE_FIELD",
                status_code=422,
                detail=f"{required_field} cannot be null.",
            )

    if "name" in changes:
        changes["name"] = changes["name"].strip()
        if not changes["name"]:
            raise AppException(code="INVALID_PACKAGE_NAME", status_code=422, detail="Package name is required.")
        duplicate = await db.scalar(
            select(CounselingPackageModel).where(
                CounselingPackageModel.name == changes["name"],
                CounselingPackageModel.id != package_id,
            )
        )
        if duplicate:
            raise AppException(code="PACKAGE_NAME_EXISTS", status_code=409, detail="A package with this name already exists.")

    if "currency" in changes:
        changes["currency"] = changes["currency"].upper()

    for field, value in changes.items():
        setattr(package, field, value)

    await db.flush()
    await db.refresh(package)
    return SuccessEnvelope(statusCode=200, data=_package_response(package))


@router.delete(
    "/packages/{package_id}",
    response_model=SuccessEnvelope[CounselingPackageResponse],
    summary="Archive a counseling package",
)
async def archive_counseling_package(
    package_id: int,
    current_user: User = Depends(require_permission("counseling_package:manage")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timezone

    package = await db.scalar(
        select(CounselingPackageModel).where(
            CounselingPackageModel.id == package_id,
            CounselingPackageModel.deleted_at.is_(None),
        )
    )

    if package is None:
        raise AppException(
            code="PACKAGE_NOT_FOUND",
            status_code=404,
            detail="Counseling package not found.",
        )

    await _ensure_package_manage_access(package, current_user, rbac_repo)

    package.is_active = False
    package.deleted_at = datetime.now(timezone.utc)

    await db.flush()
    await db.refresh(package)

    return SuccessEnvelope(statusCode=200, data=_package_response(package))


DOMAIN_TO_APP = {
    SlotNotFoundError: ("SLOT_NOT_FOUND", 404),
    BookingNotFoundError: ("BOOKING_NOT_FOUND", 404),
    SlotNotAvailableError: ("SLOT_NOT_AVAILABLE", 409),
    SelfBookingNotAllowedError: ("SELF_BOOKING_NOT_ALLOWED", 403),
    InvalidSlotTimeError: ("INVALID_SLOT_TIME", 422),
    SlotOverlapError: ("SLOT_OVERLAP", 409),
    InvalidSlotStatusTransitionError: ("INVALID_SLOT_STATUS_TRANSITION", 422),
    InvalidBookingStatusTransitionError: ("INVALID_BOOKING_STATUS_TRANSITION", 422),
    NotSlotOwnerError: ("NOT_SLOT_OWNER", 403),
    NotBookingOwnerError: ("NOT_BOOKING_OWNER", 403),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)
    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


def _slot_model_response(
    slot: CounselingSlotModel,
    instructor_name: str | None = None,
    instructor_profile_slug: str | None = None,
) -> SlotResponse:
    return SlotResponse(
        uuid=str(slot.uuid),
        instructor_id=slot.instructor_id,
        instructor_name=instructor_name,
        instructor_profile_slug=instructor_profile_slug,
        start_time=slot.start_time,
        end_time=slot.end_time,
        status=SlotStatus(slot.status),
        package_id=slot.package_id,
        package_name=slot.package_name,
        duration_minutes=slot.duration_minutes,
        price=slot.price,
        currency=slot.currency,
        session_mode=slot.session_mode,
        meeting_url=slot.meeting_url,
        venue_address=slot.venue_address,
        payment_flow=slot.payment_flow,
        created_at=slot.created_at,
        updated_at=slot.updated_at,
    )


@router.post(
    "/slots",
    response_model=SuccessEnvelope[SlotResponse],
    status_code=201,
    responses={422: {"model": ErrorEnvelope, "description": "Invalid slot time"}},
    summary="Create a counseling slot",
)
async def create_slot(
    request: CreateSlotRequest,
    current_user: User = Depends(require_permission("counseling:slot:create")),
    use_case: CreateSlotUseCase = Depends(get_create_slot_use_case),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    if request.package_id is None:
        raise AppException(
            code="PACKAGE_REQUIRED",
            status_code=422,
            detail="Select an active counseling package before creating a slot.",
        )

    package = await db.scalar(
        select(CounselingPackageModel).where(
            CounselingPackageModel.id == request.package_id,
            CounselingPackageModel.is_active.is_(True),
            CounselingPackageModel.deleted_at.is_(None),
        )
    )
    if package is None:
        raise AppException(
            code="PACKAGE_NOT_AVAILABLE",
            status_code=404,
            detail="The selected counseling package does not exist or is inactive.",
        )

    session_mode = request.session_mode.strip().lower()
    if session_mode not in {"online", "offline"}:
        raise AppException(code="INVALID_SESSION_MODE", status_code=422, detail="Session mode must be online or offline.")

    duration_seconds = (request.end_time - request.start_time).total_seconds()
    if duration_seconds != package.duration_minutes * 60:
        raise AppException(
            code="PACKAGE_DURATION_MISMATCH",
            status_code=422,
            detail=f"This package requires a slot duration of {package.duration_minutes} minutes.",
        )

    if session_mode == "online":
        if not request.meeting_url or not request.meeting_url.strip():
            raise AppException(code="MEETING_URL_REQUIRED", status_code=422, detail="Meeting URL is required for online sessions.")
        meeting_url = request.meeting_url.strip()
        venue_address = None
    else:
        if not request.venue_address or not request.venue_address.strip():
            raise AppException(code="VENUE_ADDRESS_REQUIRED", status_code=422, detail="Venue address is required for offline sessions.")
        meeting_url = None
        venue_address = request.venue_address.strip()

    command = CreateSlotCommand(
        instructor_id=current_user.id,
        start_time=request.start_time,
        end_time=request.end_time,
        package_id=package.id,
        package_name=package.name,
        duration_minutes=package.duration_minutes,
        price=package.price,
        currency=package.currency,
        session_mode=session_mode,
        meeting_url=meeting_url,
        venue_address=venue_address,
        payment_flow=request.payment_flow,
    )
    try:
        result = await use_case.execute(command)
    except (InvalidSlotTimeError, SlotOverlapError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=201, data=SlotResponse.from_entity(result.slot))


@router.get(
    "/slots",
    response_model=SuccessEnvelope[SlotListResponse],
    summary="List counseling slots",
)
async def list_slots(
    instructor_id: int | None = Query(default=None, description="Filter by instructor ID."),
    status: SlotStatus | None = Query(default=None, description="Filter by slot status."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_permission("counseling:slot:list")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    roles = await rbac_repo.get_user_roles(current_user.id)
    role_names = {role.name for role in roles}
    is_admin = current_user.is_superuser or bool({"admin", "superadmin"} & role_names)
    is_instructor = "instructor" in role_names
    is_student = "student" in role_names

    filters = [CounselingSlotModel.deleted_at.is_(None)]
    if instructor_id is not None:
        filters.append(CounselingSlotModel.instructor_id == instructor_id)

    # Students must never override this with a status query parameter.
    if is_student and not is_admin and not is_instructor:
        filters.append(
            CounselingSlotModel.status.in_([
                SlotStatus.OPEN.value,
                SlotStatus.PENDING.value,
                SlotStatus.BOOKED.value,
            ])
        )
    elif status is not None:
        filters.append(CounselingSlotModel.status == status.value)

    count_stmt = select(func.count()).select_from(CounselingSlotModel).where(*filters)
    total = await db.scalar(count_stmt) or 0

    stmt = (
        select(
            CounselingSlotModel,
            UserModel.first_name,
            UserModel.last_name,
            InstructorProfileModel.slug,
        )
        .outerjoin(
            UserModel,
            UserModel.id == CounselingSlotModel.instructor_id,
        )
        .outerjoin(
            InstructorProfileModel,
            (InstructorProfileModel.user_id == CounselingSlotModel.instructor_id)
            & InstructorProfileModel.is_published.is_(True),
        )
        .where(*filters)
        .order_by(CounselingSlotModel.start_time.asc())
        .offset(offset)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()

    slot_ids = [slot.id for slot, _, _, _ in rows]
    active_slot_ids: set[int] = set()
    if slot_ids:
        active_slot_ids = set(
            (
                await db.scalars(
                    select(CounselingBookingModel.slot_id).where(
                        CounselingBookingModel.slot_id.in_(slot_ids),
                        CounselingBookingModel.status.in_(["pending", "approved"]),
                    )
                )
            ).all()
        )

    slots = []
    for slot, first_name, last_name, profile_slug in rows:
        response = _slot_model_response(
            slot,
            instructor_name=" ".join(
                part.strip() for part in (first_name, last_name) if part and part.strip()
            ) or None,
            instructor_profile_slug=profile_slug,
        )
        is_booked = (
            slot.status in (SlotStatus.PENDING.value, SlotStatus.BOOKED.value)
            or slot.id in active_slot_ids
        )
        slots.append(
            response.model_copy(
                update={
                    "is_booked": is_booked,
                    "meeting_url": None if is_student else response.meeting_url,
                }
            )
        )

    return SuccessEnvelope(
        statusCode=200,
        data=SlotListResponse(
            items=slots,
            total=total,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/slots/{uuid}",
    response_model=SuccessEnvelope[SlotResponse],
    responses={404: {"model": ErrorEnvelope, "description": "Slot not found"}},
    summary="Get a counseling slot by UUID",
)
async def get_slot(
    uuid: str,
    current_user: User = Depends(require_permission("counseling:slot:read")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    slot = await db.scalar(
        select(CounselingSlotModel).where(
            CounselingSlotModel.uuid == uuid,
            CounselingSlotModel.deleted_at.is_(None),
        )
    )
    if slot is None:
        raise AppException(code="SLOT_NOT_FOUND", status_code=404, detail="Counseling slot not found.")

    assert current_user.id is not None
    roles = await rbac_repo.get_user_roles(current_user.id)
    role_names = {role.name for role in roles}
    is_privileged = current_user.is_superuser or bool({"admin", "superadmin", "instructor"} & role_names)
    if "student" in role_names and not is_privileged and slot.status != SlotStatus.OPEN.value:
        raise AppException(code="SLOT_NOT_FOUND", status_code=404, detail="Counseling slot not found.")

    return SuccessEnvelope(statusCode=200, data=_slot_model_response(slot))


@router.post(
    "/slots/{uuid}/cancel",
    response_model=SuccessEnvelope[SlotResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Slot not found"},
        403: {"model": ErrorEnvelope, "description": "Not the slot owner"},
        422: {"model": ErrorEnvelope, "description": "Slot already cancelled"},
    },
    summary="Cancel a counseling slot",
)
async def cancel_slot(
    uuid: str,
    current_user: User = Depends(require_permission("counseling:slot:cancel")),
    use_case: CancelSlotUseCase = Depends(get_cancel_slot_use_case),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    assert current_user.id is not None
    is_admin = await _is_package_admin(current_user, rbac_repo)
    command = CancelSlotCommand(
        uuid=uuid,
        current_user_id=current_user.id,
        is_superuser=current_user.is_superuser,
        is_admin=is_admin,
    )
    try:
        result = await use_case.execute(command)
    except (SlotNotFoundError, NotSlotOwnerError, InvalidSlotStatusTransitionError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=SlotResponse.from_entity(result.slot))


@router.patch(
    "/slots/{uuid}",
    response_model=SuccessEnvelope[SlotResponse],
    summary="Update a counseling slot",
)
async def update_slot(
    uuid: str,
    request: CounselingSlotUpdateRequest,
    current_user: User = Depends(require_permission("counseling:slot:update")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    is_admin = await _is_package_admin(current_user, rbac_repo)

    slot = await db.scalar(
        select(CounselingSlotModel).where(
            CounselingSlotModel.uuid == uuid,
            CounselingSlotModel.deleted_at.is_(None),
        )
    )
    if slot is None:
        raise AppException(code="SLOT_NOT_FOUND", status_code=404, detail="Counseling slot not found.")
    if not is_admin and slot.instructor_id != current_user.id:
        raise AppException(code="NOT_SLOT_OWNER", status_code=403, detail="You can only edit your own slots.")
    if slot.status != SlotStatus.OPEN.value:
        raise AppException(code="SLOT_NOT_EDITABLE", status_code=409, detail="Only open slots can be edited.")

    active_booking_id = await db.scalar(
        select(CounselingBookingModel.id).where(
            CounselingBookingModel.slot_id == slot.id,
            CounselingBookingModel.status.in_(["pending", "approved"]),
        ).limit(1)
    )
    if active_booking_id is not None:
        raise AppException(code="SLOT_HAS_ACTIVE_BOOKING", status_code=409, detail="This slot has an active booking and cannot be edited.")

    changes = request.model_dump(exclude_unset=True)
    if not changes:
        raise AppException(code="EMPTY_UPDATE", status_code=422, detail="Provide at least one field to update.")

    start_time = changes.get("start_time", slot.start_time)
    end_time = changes.get("end_time", slot.end_time)
    if start_time is None or end_time is None or start_time >= end_time:
        raise AppException(code="INVALID_SLOT_TIME", status_code=422, detail="Slot end time must be after start time.")

    duration_minutes = slot.duration_minutes
    if "package_id" in changes:
        if changes["package_id"] is None:
            raise AppException(code="PACKAGE_REQUIRED", status_code=422, detail="A counseling package is required.")
        package = await db.scalar(
            select(CounselingPackageModel).where(
                CounselingPackageModel.id == changes["package_id"],
                CounselingPackageModel.is_active.is_(True),
                CounselingPackageModel.deleted_at.is_(None),
            )
        )
        if package is None:
            raise AppException(code="PACKAGE_NOT_AVAILABLE", status_code=404, detail="The selected package is not available.")
        slot.package_id = package.id
        slot.package_name = package.name
        slot.duration_minutes = package.duration_minutes
        slot.price = package.price
        slot.currency = package.currency
        duration_minutes = package.duration_minutes

    if duration_minutes is not None and (end_time - start_time).total_seconds() != duration_minutes * 60:
        raise AppException(code="PACKAGE_DURATION_MISMATCH", status_code=422, detail=f"This package requires a {duration_minutes}-minute slot.")

    session_mode = changes.get("session_mode", slot.session_mode)
    meeting_url = changes.get("meeting_url", slot.meeting_url)
    venue_address = changes.get("venue_address", slot.venue_address)

    if session_mode == "online":
        if not meeting_url or not meeting_url.strip():
            raise AppException(code="MEETING_URL_REQUIRED", status_code=422, detail="Meeting URL is required for online sessions.")
        meeting_url = meeting_url.strip()
        venue_address = None
    elif session_mode == "offline":
        if not venue_address or not venue_address.strip():
            raise AppException(code="VENUE_ADDRESS_REQUIRED", status_code=422, detail="Venue address is required for offline sessions.")
        venue_address = venue_address.strip()
        meeting_url = None
    else:
        raise AppException(code="INVALID_SESSION_MODE", status_code=422, detail="Session mode must be online or offline.")

    # Prevent overlap with another non-cancelled slot owned by this instructor.
    other_slots = (
        await db.scalars(
            select(CounselingSlotModel).where(
                CounselingSlotModel.instructor_id == slot.instructor_id,
                CounselingSlotModel.id != slot.id,
                CounselingSlotModel.deleted_at.is_(None),
                CounselingSlotModel.status != SlotStatus.CANCELLED.value,
            )
        )
    ).all()
    if any(other.start_time < end_time and other.end_time > start_time for other in other_slots):
        raise AppException(code="SLOT_OVERLAP", status_code=409, detail="This time overlaps another counseling slot.")

    slot.start_time = start_time
    slot.end_time = end_time
    slot.session_mode = session_mode
    slot.meeting_url = meeting_url
    slot.venue_address = venue_address
    if "payment_flow" in changes:
        slot.payment_flow = changes["payment_flow"]

    await db.commit()
    await db.refresh(slot)
    return SuccessEnvelope(statusCode=200, data=_slot_model_response(slot))


@router.delete(
    "/slots/{uuid}",
    response_model=SuccessEnvelope[SlotResponse],
    summary="Archive a counseling slot",
)
async def delete_slot(
    uuid: str,
    current_user: User = Depends(require_permission("counseling:slot:delete")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    is_admin = await _is_package_admin(current_user, rbac_repo)

    slot = await db.scalar(
        select(CounselingSlotModel).where(
            CounselingSlotModel.uuid == uuid,
            CounselingSlotModel.deleted_at.is_(None),
        )
    )
    if slot is None:
        raise AppException(code="SLOT_NOT_FOUND", status_code=404, detail="Counseling slot not found.")
    if not is_admin and slot.instructor_id != current_user.id:
        raise AppException(code="NOT_SLOT_OWNER", status_code=403, detail="You can only archive your own slots.")

    active_booking_id = await db.scalar(
        select(CounselingBookingModel.id).where(
            CounselingBookingModel.slot_id == slot.id,
            CounselingBookingModel.status.in_(["pending", "approved"]),
        ).limit(1)
    )
    if active_booking_id is not None:
        raise AppException(code="SLOT_HAS_ACTIVE_BOOKING", status_code=409, detail="This slot has an active booking and cannot be archived.")

    slot.status = SlotStatus.CANCELLED.value
    slot.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(slot)
    return SuccessEnvelope(statusCode=200, data=_slot_model_response(slot))


@router.post(
    "/bookings",
    response_model=SuccessEnvelope[BookingResponse],
    status_code=201,
    responses={
        404: {"model": ErrorEnvelope, "description": "Slot not found"},
        409: {"model": ErrorEnvelope, "description": "Slot not available"},
        403: {"model": ErrorEnvelope, "description": "Self-booking not allowed"},
    },
    summary="Apply to a counseling slot",
)
async def apply_to_slot(
    request: ApplyToSlotRequest,
    current_user: User = Depends(require_permission("counseling:booking:apply")),
    use_case: ApplyToSlotUseCase = Depends(get_apply_to_slot_use_case),
):
    assert current_user.id is not None
    command = ApplyToSlotCommand(slot_uuid=request.slot_uuid, student_id=current_user.id)
    try:
        result = await use_case.execute(command)
    except (SlotNotFoundError, SlotNotAvailableError, SelfBookingNotAllowedError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=201, data=BookingResponse.from_entity(result.booking))


@router.get(
    "/bookings/me",
    response_model=SuccessEnvelope[BookingListResponse],
    summary="List the caller's own counseling bookings",
)
async def list_own_bookings(
    status: BookingStatus | None = Query(default=None, description="Filter by booking status."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_permission("counseling:booking:list_own")),
    use_case: ListOwnBookingsUseCase = Depends(get_list_own_bookings_use_case),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    query = ListOwnBookingsQuery(
        student_id=current_user.id,
        status=status.value if status else None,
        pagination=PaginationParams(offset=offset, limit=limit),
    )
    result = await use_case.execute(query)

    booking_slot_ids = {booking.slot_id for booking in result.page.items}
    slot_details: dict[int, dict] = {}

    if booking_slot_ids:
        detail_rows = (
            await db.execute(
                select(
                    CounselingSlotModel.id,
                    CounselingSlotModel.package_name,
                    CounselingSlotModel.start_time,
                    CounselingSlotModel.end_time,
                    CounselingSlotModel.duration_minutes,
                    CounselingSlotModel.session_mode,
                    CounselingSlotModel.price,
                    CounselingSlotModel.currency,
                    UserModel.first_name,
                    UserModel.last_name,
                    InstructorProfileModel.slug,
                )
                .outerjoin(
                    UserModel,
                    UserModel.id == CounselingSlotModel.instructor_id,
                )
                .outerjoin(
                    InstructorProfileModel,
                    (InstructorProfileModel.user_id == CounselingSlotModel.instructor_id)
                    & InstructorProfileModel.is_published.is_(True),
                )
                .where(CounselingSlotModel.id.in_(booking_slot_ids))
            )
        ).all()

        for row in detail_rows:
            (
                slot_id, package_name, start_time, end_time, duration_minutes,
                session_mode, price, currency, first_name, last_name, profile_slug,
            ) = row
            instructor_name = " ".join(
                part.strip()
                for part in (first_name, last_name)
                if part and part.strip()
            ) or None
            slot_details[slot_id] = {
                "package_name": package_name,
                "instructor_name": instructor_name,
                "instructor_profile_slug": profile_slug,
                "start_time": start_time,
                "end_time": end_time,
                "duration_minutes": duration_minutes,
                "session_mode": session_mode,
                "price": price,
                "currency": currency,
            }

    booking_items = [
        BookingResponse.from_entity(booking).model_copy(
            update=slot_details.get(booking.slot_id, {})
        )
        for booking in result.page.items
    ]

    return SuccessEnvelope(
        statusCode=200,
        data=BookingListResponse(
            items=booking_items,
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )



@router.get(
    "/bookings/me/{booking_uuid}",
    response_model=SuccessEnvelope[BookingDetailResponse],
    summary="Get the caller's own counseling booking details",
)
async def get_own_booking_details(
    booking_uuid: str,
    current_user: User = Depends(require_permission("counseling:booking:list_own")),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None

    try:
        parsed_uuid = UUID(booking_uuid)
    except ValueError:
        raise HTTPException(status_code=404, detail="Counseling booking not found.")

    row = (
        await db.execute(
            select(
                CounselingBookingModel,
                CounselingSlotModel,
                UserModel.first_name,
                UserModel.last_name,
                InstructorProfileModel.slug,
            )
            .join(
                CounselingSlotModel,
                CounselingSlotModel.id == CounselingBookingModel.slot_id,
            )
            .outerjoin(
                UserModel,
                UserModel.id == CounselingSlotModel.instructor_id,
            )
            .outerjoin(
                InstructorProfileModel,
                (InstructorProfileModel.user_id == CounselingSlotModel.instructor_id)
                & InstructorProfileModel.is_published.is_(True),
            )
            .where(
                CounselingBookingModel.uuid == parsed_uuid,
                CounselingBookingModel.student_id == current_user.id,
            )
        )
    ).first()

    if row is None:
        raise HTTPException(status_code=404, detail="Counseling booking not found.")

    booking, slot, first_name, last_name, profile_slug = row

    payment = (
        await db.execute(
            select(PaymentModel)
            .where(PaymentModel.counseling_booking_id == booking.id)
            .order_by(PaymentModel.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    instructor_name = " ".join(
        part.strip()
        for part in (first_name, last_name)
        if part and part.strip()
    ) or None

    # Private session access is released only after approval and payment clearance.
    session_access_allowed = (
        booking.status == "approved"
        and booking.payment_status in ("paid", "not_required")
    )

    data = BookingDetailResponse.from_entity(booking).model_copy(
        update={
            "package_name": slot.package_name,
            "instructor_name": instructor_name,
            "instructor_profile_slug": profile_slug,
            "start_time": slot.start_time,
            "end_time": slot.end_time,
            "duration_minutes": slot.duration_minutes,
            "session_mode": slot.session_mode,
            "price": slot.price,
            "currency": slot.currency,
            "meeting_url": slot.meeting_url if session_access_allowed else None,
            "venue_address": slot.venue_address if session_access_allowed else None,
            "payment_provider": payment.provider if payment else None,
            "payment_amount": payment.amount if payment else None,
            "payment_currency": payment.currency if payment else None,
            "payment_transaction_id": payment.gateway_transaction_id if payment else None,
            "payment_reference": payment.merchant_ref if payment else None,
            "payment_gateway_status": payment.gateway_status if payment else None,
            "payment_paid_at": payment.paid_at if payment else None,
            "payment_created_at": payment.created_at if payment else None,
        }
    )

    return SuccessEnvelope(statusCode=200, data=data)


@router.get("/bookings", response_model=SuccessEnvelope[BookingListResponse], summary="List counseling bookings")
async def list_bookings(
    slot_id: int | None = Query(default=None, description="Filter by slot ID."),
    student_id: int | None = Query(default=None, description="Filter by student ID. Superuser only."),
    status: BookingStatus | None = Query(default=None, description="Filter by booking status."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_permission("counseling:booking:list")),
    use_case: ListBookingsUseCase = Depends(get_list_bookings_use_case),
    db: AsyncSession = Depends(get_db),
):
    assert current_user.id is not None
    instructor_id = None if current_user.is_superuser else current_user.id
    query = ListBookingsQuery(
        slot_id=slot_id,
        student_id=student_id if current_user.is_superuser else None,
        instructor_id=instructor_id,
        status=status.value if status else None,
        pagination=PaginationParams(offset=offset, limit=limit),
    )
    result = await use_case.execute(query)

    bookings = result.page.items
    slot_ids = {booking.slot_id for booking in bookings}
    student_ids = {booking.student_id for booking in bookings}
    slot_details: dict[int, dict] = {}
    student_names: dict[int, str] = {}

    if slot_ids:
        detail_rows = (
            await db.execute(
                select(
                    CounselingSlotModel.id,
                    CounselingSlotModel.package_name,
                    CounselingSlotModel.start_time,
                    CounselingSlotModel.end_time,
                    CounselingSlotModel.duration_minutes,
                    CounselingSlotModel.session_mode,
                    CounselingSlotModel.price,
                    CounselingSlotModel.currency,
                    UserModel.first_name,
                    UserModel.last_name,
                    InstructorProfileModel.slug,
                )
                .outerjoin(
                    UserModel,
                    UserModel.id == CounselingSlotModel.instructor_id,
                )
                .outerjoin(
                    InstructorProfileModel,
                    (InstructorProfileModel.user_id == CounselingSlotModel.instructor_id)
                    & InstructorProfileModel.is_published.is_(True),
                )
                .where(CounselingSlotModel.id.in_(slot_ids))
            )
        ).all()

        for row in detail_rows:
            (
                slot_id, package_name, start_time, end_time, duration_minutes,
                session_mode, price, currency, first_name, last_name, profile_slug,
            ) = row
            instructor_name = " ".join(
                part.strip()
                for part in (first_name, last_name)
                if part and part.strip()
            ) or None
            slot_details[slot_id] = {
                "package_name": package_name,
                "instructor_name": instructor_name,
                "instructor_profile_slug": profile_slug,
                "start_time": start_time,
                "end_time": end_time,
                "duration_minutes": duration_minutes,
                "session_mode": session_mode,
                "price": price,
                "currency": currency,
            }

    if student_ids:
        student_rows = (
            await db.execute(
                select(UserModel.id, UserModel.first_name, UserModel.last_name)
                .where(UserModel.id.in_(student_ids))
            )
        ).all()

        for user_id, first_name, last_name in student_rows:
            student_names[user_id] = " ".join(
                part.strip()
                for part in (first_name, last_name)
                if part and part.strip()
            ) or f"Student #{user_id}"

    booking_items = [
        BookingResponse.from_entity(booking).model_copy(
            update={
                **slot_details.get(booking.slot_id, {}),
                "student_name": student_names.get(
                    booking.student_id, f"Student #{booking.student_id}"
                ),
            }
        )
        for booking in bookings
    ]

    return SuccessEnvelope(
        statusCode=200,
        data=BookingListResponse(
            items=booking_items,
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.post(
    "/bookings/{uuid}/approve",
    response_model=SuccessEnvelope[BookingResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Booking or slot not found"},
        403: {"model": ErrorEnvelope, "description": "Not the slot owner"},
        422: {"model": ErrorEnvelope, "description": "Booking is not pending"},
    },
    summary="Approve a counseling booking",
)
async def approve_booking(
    uuid: str,
    current_user: User = Depends(require_permission("counseling:booking:approve")),
    use_case: ApproveBookingUseCase = Depends(get_approve_booking_use_case),
):
    assert current_user.id is not None
    command = ApproveBookingCommand(uuid=uuid, current_user_id=current_user.id, is_superuser=current_user.is_superuser)
    try:
        result = await use_case.execute(command)
    except (BookingNotFoundError, SlotNotFoundError, NotSlotOwnerError, InvalidBookingStatusTransitionError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BookingResponse.from_entity(result.booking))


@router.post(
    "/bookings/{uuid}/reject",
    response_model=SuccessEnvelope[BookingResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Booking or slot not found"},
        403: {"model": ErrorEnvelope, "description": "Not the slot owner"},
        422: {"model": ErrorEnvelope, "description": "Booking is not pending"},
    },
    summary="Reject a counseling booking",
)
async def reject_booking(
    uuid: str,
    current_user: User = Depends(require_permission("counseling:booking:reject")),
    use_case: RejectBookingUseCase = Depends(get_reject_booking_use_case),
):
    assert current_user.id is not None
    command = RejectBookingCommand(uuid=uuid, current_user_id=current_user.id, is_superuser=current_user.is_superuser)
    try:
        result = await use_case.execute(command)
    except (BookingNotFoundError, SlotNotFoundError, NotSlotOwnerError, InvalidBookingStatusTransitionError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BookingResponse.from_entity(result.booking))


@router.post(
    "/bookings/{uuid}/cancel",
    response_model=SuccessEnvelope[BookingResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Booking or slot not found"},
        403: {"model": ErrorEnvelope, "description": "Not the booking owner"},
        422: {"model": ErrorEnvelope, "description": "Booking cannot be cancelled from its current status"},
    },
    summary="Cancel a counseling booking",
)
async def cancel_booking(
    uuid: str,
    current_user: User = Depends(require_permission("counseling:booking:cancel")),
    use_case: CancelBookingUseCase = Depends(get_cancel_booking_use_case),
):
    assert current_user.id is not None
    command = CancelBookingCommand(uuid=uuid, current_user_id=current_user.id)
    try:
        result = await use_case.execute(command)
    except (BookingNotFoundError, SlotNotFoundError, NotBookingOwnerError, InvalidBookingStatusTransitionError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BookingResponse.from_entity(result.booking))


async def _get_accessible_counseling_booking(
    booking_uuid: str,
    current_user: User,
    db: AsyncSession,
) -> tuple[CounselingBookingModel, CounselingSlotModel, str]:
    """Resolve a booking only when the caller is a participant or an admin."""
    try:
        booking_uuid_value = UUID(booking_uuid)
    except ValueError:
        raise HTTPException(status_code=404, detail="Counseling booking not found")

    result = await db.execute(
        select(CounselingBookingModel, CounselingSlotModel)
        .join(
            CounselingSlotModel,
            CounselingSlotModel.id == CounselingBookingModel.slot_id,
        )
        .where(CounselingBookingModel.uuid == booking_uuid_value)
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=404, detail="Counseling booking not found")

    booking, slot = row
    if current_user.id is None:
        raise HTTPException(status_code=404, detail="Counseling booking not found")

    if current_user.id == booking.student_id:
        return booking, slot, "student"

    if current_user.id == slot.instructor_id:
        return booking, slot, "staff"

    is_admin = current_user.is_superuser
    if not is_admin:
        admin_result = await db.execute(
            select(RoleModel.id)
            .join(UserRoleModel, UserRoleModel.role_id == RoleModel.id)
            .where(
                UserRoleModel.user_id == current_user.id,
                func.lower(RoleModel.name).in_(("admin", "superadmin")),
            )
            .limit(1)
        )
        is_admin = admin_result.scalar_one_or_none() is not None

    if is_admin:
        return booking, slot, "staff"

    # Do not disclose whether another user's booking exists.
    raise HTTPException(status_code=404, detail="Counseling booking not found")


@router.get(
    "/bookings/{booking_uuid}/messages",
    response_model=SuccessEnvelope[list[CounselingBookingMessageResponse]],
    summary="List messages for a counseling booking",
)
async def list_counseling_booking_messages(
    booking_uuid: str,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    booking, _, _ = await _get_accessible_counseling_booking(
        booking_uuid, current_user, db
    )

    result = await db.execute(
        select(CounselingBookingMessageModel)
        .where(CounselingBookingMessageModel.booking_id == booking.id)
        .order_by(
            CounselingBookingMessageModel.created_at.asc(),
            CounselingBookingMessageModel.id.asc(),
        )
    )
    messages = result.scalars().all()

    return SuccessEnvelope(
        statusCode=200,
        data=[
            CounselingBookingMessageResponse(
                uuid=str(message.uuid),
                booking_uuid=str(booking.uuid),
                sender_user_id=message.sender_user_id,
                sender_role=message.sender_role,
                body=message.body,
                created_at=message.created_at,
            )
            for message in messages
        ],
    )


@router.post(
    "/bookings/{booking_uuid}/messages",
    response_model=SuccessEnvelope[CounselingBookingMessageResponse],
    status_code=201,
    summary="Send a message in a counseling booking conversation",
)
async def create_counseling_booking_message(
    booking_uuid: str,
    request: CounselingBookingMessageCreate,
    current_user: User = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    booking, slot, sender_role = await _get_accessible_counseling_booking(
        booking_uuid, current_user, db
    )

    body = request.body.strip()
    if not body:
        raise HTTPException(status_code=422, detail="Message body cannot be empty")

    message = CounselingBookingMessageModel(
        booking_id=booking.id,
        sender_user_id=current_user.id,
        sender_role=sender_role,
        body=body,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)

    # Notify the other participant. Message persistence must not depend on
    # external email or WhatsApp provider availability.
    recipient_id = (
        slot.instructor_id if sender_role == "student" else booking.student_id
    )

    if recipient_id != current_user.id:
        try:
            await _queue_and_send(
                recipient_id=recipient_id,
                channels=(
                    NotificationChannel.IN_APP,
                    NotificationChannel.EMAIL,
                    NotificationChannel.WHATSAPP,
                ),
                type=(
                    "counseling.message.student_replied"
                    if sender_role == "student"
                    else "counseling.message.staff_replied"
                ),
                title=(
                    "New student message about your counseling booking"
                    if sender_role == "student"
                    else "New reply on your counseling booking"
                ),
                body=body[:3000],
                payload={
                    "source": "counseling",
                    "booking_uuid": str(booking.uuid),
                    "message_uuid": str(message.uuid),
                    "sender_role": sender_role,
                },
                dedupe_key=f"counseling.message:{message.id}:{recipient_id}",
            )
        except Exception:
            # Keep the saved conversation even if notification delivery fails.
            import logging
            logging.getLogger(__name__).exception(
                "Counseling message notification failed for message %s",
                message.id,
            )

    return SuccessEnvelope(
        statusCode=201,
        data=CounselingBookingMessageResponse(
            uuid=str(message.uuid),
            booking_uuid=str(booking.uuid),
            sender_user_id=message.sender_user_id,
            sender_role=message.sender_role,
            body=message.body,
            created_at=message.created_at,
        ),
    )

