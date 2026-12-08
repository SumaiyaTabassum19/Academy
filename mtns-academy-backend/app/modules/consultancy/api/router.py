from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile, status, HTTPException
from fastapi.responses import FileResponse
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from app.core.database import get_db
from app.modules.consultancy.infrastructure.persistence.models import ConsultancyServiceModel, ConsultancyRequestModel, InstructorProfileModel, ConsultancyServiceAssignmentModel, ConsultancyRequestMessageModel
from pathlib import Path
from uuid import uuid4
from app.modules.service_request_attachments import save_attachments, attachment_path

from app.core.exceptions import AppException
from app.core.pagination import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    PaginationParams,
)
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.auth.api.dependencies import (
    require_permission,
    _has_permission,
    get_rbac_repo,
    get_cache_service,
)
from app.modules.consultancy.api.dependencies import (
    get_create_profile_use_case,
    get_create_my_profile_use_case,
    get_delete_profile_use_case,
    get_list_active_instructor_candidates_use_case,
    get_list_profiles_use_case,
    get_my_profile_use_case,
    get_update_my_profile_use_case,
    get_update_profile_use_case,
)
from app.modules.consultancy.api.schemas import (
    AdminProfileUpdateRequest,
    InstructorProfileListResponse,
    InstructorCandidateResponse,
    InstructorProfileResponse,
    ProfileCreateRequest,
    MyProfileCreateRequest,
    ProfileUpdateRequest,
)
from app.modules.consultancy.domain.exceptions import (
    InstructorProfileAlreadyExistsError,
    InstructorProfileNotFoundError,
    InvalidInstructorProfileError,
)
from app.modules.consultancy.use_cases.profile_use_cases import (
    CreateInstructorProfileUseCase,
    CreateMyInstructorProfileUseCase,
    DeleteInstructorProfileUseCase,
    GetMyInstructorProfileUseCase,
    ListActiveInstructorCandidatesUseCase,
    ListInstructorProfilesUseCase,
    UpdateInstructorProfileUseCase,
    UpdateMyInstructorProfileUseCase,
)
from app.modules.user.domain.entities import User
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.rbac.infrastructure.persistence.models import UserRoleModel, RoleModel
from app.modules.notification.domain.entities import NotificationChannel
from app.modules.notification.infrastructure.event_handlers import _queue_and_send


router = APIRouter(
    prefix="/consultancy",
    tags=["consultancy-management"],
    route_class=CleanRoute,
)


def _raise_profile_error(exc: Exception) -> None:
    if isinstance(exc, InstructorProfileNotFoundError):
        raise AppException(
            code="INSTRUCTOR_PROFILE_NOT_FOUND",
            status_code=404,
            detail=str(exc),
        ) from exc

    if isinstance(exc, InstructorProfileAlreadyExistsError):
        raise AppException(
            code="INSTRUCTOR_PROFILE_ALREADY_EXISTS",
            status_code=409,
            detail=str(exc),
        ) from exc

    if isinstance(exc, InvalidInstructorProfileError):
        raise AppException(
            code="INVALID_INSTRUCTOR_PROFILE",
            status_code=422,
            detail=str(exc),
        ) from exc

    raise exc


@router.get(
    "/profiles",
    response_model=SuccessEnvelope[InstructorProfileListResponse],
    summary="List instructor profiles for administrators",
)
async def list_profiles(
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
    ),
    current_user: User = Depends(
        require_permission("consultancy_profile:manage")
    ),
    use_case: ListInstructorProfilesUseCase = Depends(
        get_list_profiles_use_case
    ),
):
    profiles, total = await use_case.execute(
        search=search,
        pagination=PaginationParams(offset=offset, limit=limit),
    )

    return SuccessEnvelope(
        statusCode=200,
        data=InstructorProfileListResponse(
            items=[
                InstructorProfileResponse.from_entity(profile)
                for profile in profiles
            ],
            total=total,
            offset=offset,
            limit=limit,
        ),
    )


@router.get(
    "/instructors",
    response_model=SuccessEnvelope[list[InstructorCandidateResponse]],
    summary="List active instructors for profile assignment",
)
async def list_active_instructors(
    current_user: User = Depends(
        require_permission("consultancy_profile:manage")
    ),
    use_case: ListActiveInstructorCandidatesUseCase = Depends(
        get_list_active_instructor_candidates_use_case
    ),
):
    candidates = await use_case.execute()

    return SuccessEnvelope(
        statusCode=200,
        data=[
            InstructorCandidateResponse.from_entity(candidate)
            for candidate in candidates
        ],
    )


@router.get(
    "/profiles/me",
    response_model=SuccessEnvelope[InstructorProfileResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Instructor profile not found",
        }
    },
    summary="Get the authenticated instructor's profile",
)
async def get_my_profile(
    current_user: User = Depends(
        require_permission("consultancy_profile:manage_own")
    ),
    use_case: GetMyInstructorProfileUseCase = Depends(
        get_my_profile_use_case
    ),
):
    try:
        profile = await use_case.execute(current_user.id)
    except InstructorProfileNotFoundError as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=200,
        data=InstructorProfileResponse.from_entity(profile),
    )


@router.post(
    "/profiles/me",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessEnvelope[InstructorProfileResponse],
    summary="Create the authenticated instructor's own profile",
)
async def create_my_profile(
    payload: MyProfileCreateRequest,
    current_user: User = Depends(
        require_permission("consultancy_profile:manage_own")
    ),
    use_case: CreateMyInstructorProfileUseCase = Depends(
        get_create_my_profile_use_case
    ),
):
    try:
        profile = await use_case.execute(
            user_id=current_user.id,
            profile_data=payload.to_profile_data(),
        )
    except (
        InstructorProfileAlreadyExistsError,
        InvalidInstructorProfileError,
    ) as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=201,
        data=InstructorProfileResponse.from_entity(profile),
    )


@router.delete(
    "/profiles/me",
    summary="Soft-delete the authenticated instructor's own profile",
)
async def delete_my_profile(
    current_user: User = Depends(
        require_permission("consultancy_profile:manage_own")
    ),
    get_profile: GetMyInstructorProfileUseCase = Depends(
        get_my_profile_use_case
    ),
    delete_profile: DeleteInstructorProfileUseCase = Depends(
        get_delete_profile_use_case
    ),
):
    try:
        profile = await get_profile.execute(current_user.id)
        await delete_profile.execute(profile.id)
    except InstructorProfileNotFoundError as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=200,
        data={"deleted": True, "profile_id": profile.id},
    )


@router.post(
    "/profiles",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessEnvelope[InstructorProfileResponse],
    summary="Create an instructor profile",
)
async def create_profile(
    payload: ProfileCreateRequest,
    current_user: User = Depends(
        require_permission("consultancy_profile:manage")
    ),
    use_case: CreateInstructorProfileUseCase = Depends(
        get_create_profile_use_case
    ),
):
    try:
        profile = await use_case.execute(
            profile_data=payload.to_profile_data(),
            user_uuid=str(payload.user_uuid),
        )
    except (
        InstructorProfileAlreadyExistsError,
        InvalidInstructorProfileError,
    ) as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=201,
        data=InstructorProfileResponse.from_entity(profile),
    )


@router.put(
    "/profiles/me",
    response_model=SuccessEnvelope[InstructorProfileResponse],
    summary="Update the authenticated instructor's own profile",
)
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(
        require_permission("consultancy_profile:manage_own")
    ),
    use_case: UpdateMyInstructorProfileUseCase = Depends(
        get_update_my_profile_use_case
    ),
):
    try:
        profile = await use_case.execute(
            user_id=current_user.id,
            updates=payload.to_updates(),
        )
    except (
        InstructorProfileNotFoundError,
        InvalidInstructorProfileError,
    ) as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=200,
        data=InstructorProfileResponse.from_entity(profile),
    )


@router.patch(
    "/profiles/{profile_id}",
    response_model=SuccessEnvelope[InstructorProfileResponse],
    summary="Update an instructor profile as administrator",
)
async def update_profile(
    profile_id: int,
    payload: AdminProfileUpdateRequest,
    current_user: User = Depends(
        require_permission("consultancy_profile:manage")
    ),
    use_case: UpdateInstructorProfileUseCase = Depends(
        get_update_profile_use_case
    ),
):
    try:
        profile = await use_case.execute(
            profile_id=profile_id,
            updates=payload.to_updates(),
        )
    except (
        InstructorProfileNotFoundError,
        InstructorProfileAlreadyExistsError,
        InvalidInstructorProfileError,
    ) as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=200,
        data=InstructorProfileResponse.from_entity(profile),
    )


@router.delete(
    "/profiles/{profile_id}",
    summary="Soft-delete an instructor profile as administrator",
)
async def delete_profile(
    profile_id: int,
    current_user: User = Depends(
        require_permission("consultancy_profile:manage")
    ),
    use_case: DeleteInstructorProfileUseCase = Depends(
        get_delete_profile_use_case
    ),
):
    try:
        await use_case.execute(profile_id)
    except InstructorProfileNotFoundError as exc:
        _raise_profile_error(exc)

    return SuccessEnvelope(
        statusCode=200,
        data={"deleted": True, "profile_id": profile_id},
    )

# Profile photo upload
PROFILE_PHOTO_DIR = Path("/app/uploads/consultancy")
PROFILE_PHOTO_DIR.mkdir(parents=True, exist_ok=True)
PROFILE_PHOTO_MAX_BYTES = 5 * 1024 * 1024

@router.post(
    "/profiles/photo",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessEnvelope[dict[str, str]],
    summary="Upload an instructor profile photo",
)
async def upload_profile_photo(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(
        require_permission("consultancy_profile:manage_own")
    ),
):
    allowed = {
        ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
        ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
        ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
        ".webp": ("image/webp", b"RIFF"),
    }

    extension = Path(file.filename or "").suffix.lower()
    if extension not in allowed:
        raise AppException(
            code="INVALID_PROFILE_PHOTO",
            status_code=400,
            detail="Only JPG, JPEG, PNG and WebP images are allowed.",
        )

    expected_type, signature = allowed[extension]
    if file.content_type != expected_type:
        raise AppException(
            code="INVALID_PROFILE_PHOTO_TYPE",
            status_code=400,
            detail="The uploaded image content type does not match its extension.",
        )

    content = await file.read(PROFILE_PHOTO_MAX_BYTES + 1)
    await file.close()

    if len(content) > PROFILE_PHOTO_MAX_BYTES:
        raise AppException(
            code="PROFILE_PHOTO_TOO_LARGE",
            status_code=413,
            detail="Profile photo must not exceed 5 MB.",
        )

    if not content.startswith(signature):
        raise AppException(
            code="INVALID_PROFILE_PHOTO_CONTENT",
            status_code=400,
            detail="The uploaded file is not a valid image of the selected type.",
        )

    if extension == ".webp" and content[8:12] != b"WEBP":
        raise AppException(
            code="INVALID_PROFILE_PHOTO_CONTENT",
            status_code=400,
            detail="Invalid WebP image.",
        )

    filename = f"{uuid4().hex}{extension}"
    target = PROFILE_PHOTO_DIR / filename
    target.write_bytes(content)

    photo_url = (
        f"{str(request.base_url).rstrip('/')}"
        f"/uploads/consultancy/{filename}"
    )

    return SuccessEnvelope(
        statusCode=201,
        data={"photo_url": photo_url},
    )

# ================= GUIDANCEHUB_CASE_API =================

class ConsultancyServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    slug: str = Field(min_length=2, max_length=180)
    category: str = Field(default="General", max_length=100)
    description: str | None = None
    default_fee: Decimal = Field(default=Decimal("0"), ge=0, decimal_places=2)
    currency: str = Field(default="BDT", min_length=3, max_length=3)
    sort_order: int = 0
    is_active: bool = True
    application_questions: list[dict] = Field(default_factory=list, max_length=30)


class ConsultancyServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    slug: str | None = Field(default=None, min_length=2, max_length=180)
    category: str | None = Field(default=None, max_length=100)
    description: str | None = None
    default_fee: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    sort_order: int | None = None
    is_active: bool | None = None
    application_questions: list[dict] | None = Field(default=None, max_length=30)


class ConsultancyRequestCreate(BaseModel):
    service_id: int
    subject: str = Field(min_length=3, max_length=240)
    details: str = Field(min_length=10)
    target_country: str | None = Field(default=None, max_length=120)
    target_university: str | None = Field(default=None, max_length=180)
    preferred_timeline: str | None = Field(default=None, max_length=120)


class ConsultancyRequestMessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class ConsultancyAssignment(BaseModel):
    consultant_profile_id: int


class ConsultancyCaseStatusUpdate(BaseModel):
    status: str


class ConsultancyApproval(BaseModel):
    payment_type: Literal["free", "paid"]
    approved_amount: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: Literal["BDT"] = "BDT"

    @model_validator(mode="after")
    def validate_approval_amount(self):
        if self.payment_type == "paid" and (self.approved_amount is None or self.approved_amount <= 0):
            raise ValueError("A positive approved_amount is required for paid Consultancy requests.")
        return self


class ConsultancyServiceAssignmentCreate(BaseModel):
    instructor_profile_id: int = Field(gt=0)


def _consultancy_service_data(item):
    return {
        "id": item.id,
        "uuid": str(item.uuid),
        "name": item.name,
        "slug": item.slug,
        "category": item.category,
        "description": item.description,
        "default_fee": str(item.default_fee or Decimal("0")),
        "currency": item.currency or "BDT",
        "is_active": item.is_active,
        "sort_order": item.sort_order,
        "application_questions": item.application_questions or [],
    }


async def _consultancy_services_with_instructors(items, db):
    """Attach assigned instructor names to Consultancy service records."""
    items = list(items)
    if not items:
        return []

    service_ids = [item.id for item in items]

    rows = (await db.execute(
        select(
            ConsultancyServiceAssignmentModel.service_id,
            InstructorProfileModel.id.label("profile_id"),
            InstructorProfileModel.professional_title,
            UserModel.first_name,
            UserModel.last_name,
            UserModel.username,
        )
        .join(
            InstructorProfileModel,
            InstructorProfileModel.id == ConsultancyServiceAssignmentModel.instructor_profile_id,
        )
        .join(UserModel, UserModel.id == InstructorProfileModel.user_id)
        .where(ConsultancyServiceAssignmentModel.service_id.in_(service_ids))
        .order_by(InstructorProfileModel.id)
    )).all()

    grouped = {}
    for row in rows:
        name = " ".join(
            part for part in (row.first_name, row.last_name) if part
        ).strip() or row.username or f"Instructor #{row.profile_id}"

        grouped.setdefault(row.service_id, []).append({
            "profile_id": row.profile_id,
            "name": name,
            "professional_title": row.professional_title,
        })

    # If an instructor created a service but it has no assignment yet,
    # show that instructor as its manager.
    unassigned_items = [
        item for item in items
        if not grouped.get(item.id)
    ]
    creator_ids = {
        item.created_by_user_id
        for item in unassigned_items
        if item.created_by_user_id is not None
    }

    creators = {}
    if creator_ids:
        creator_rows = (await db.execute(
            select(
                UserModel.id.label("user_id"),
                InstructorProfileModel.id.label("profile_id"),
                InstructorProfileModel.professional_title,
                UserModel.first_name,
                UserModel.last_name,
                UserModel.username,
            )
            .join(
                InstructorProfileModel,
                InstructorProfileModel.user_id == UserModel.id,
            )
            .where(UserModel.id.in_(creator_ids))
        )).all()

        for row in creator_rows:
            name = " ".join(
                part for part in (row.first_name, row.last_name) if part
            ).strip() or row.username or f"Instructor #{row.profile_id}"

            creators[row.user_id] = {
                "profile_id": row.profile_id,
                "name": name,
                "professional_title": row.professional_title,
            }

    output = []
    for item in items:
        instructors = grouped.get(item.id, [])
        if not instructors:
            creator = creators.get(item.created_by_user_id)
            if creator:
                instructors = [creator]

        output.append({
            **_consultancy_service_data(item),
            "assigned_instructors": instructors,
        })

    return output


def _consultancy_request_data(item):
    return {
        "id": item.id,
        "uuid": str(item.uuid),
        "student_id": item.student_id,
        "service_id": item.service_id,
        "assigned_consultant_profile_id": item.assigned_consultant_profile_id,
        "subject": item.subject,
        "details": item.details,
        "target_country": item.target_country,
        "target_university": item.target_university,
        "preferred_timeline": item.preferred_timeline,
        "question_snapshot": item.question_snapshot or [],
        "application_answers": item.application_answers or {},
        "attachments": [
            {k: v for k, v in file.items() if k != "storage_key"}
            for file in (item.attachments or [])
        ],
        "status": item.status,
        "payment_type": item.payment_type,
        "approved_amount": item.approved_amount,
        "currency": item.currency,
        "payment_status": item.payment_status,
        "status_changed_at": item.status_changed_at,
        "history": item.history or [],
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


async def _assert_consultancy_service_manage_access(
    item,
    current_user: User,
    db,
    rbac_repo,
    cache,
):
    # Admin/Superadmin global permission bypasses ownership checks.
    if await _has_permission(
        current_user,
        "consultancy_service:manage",
        rbac_repo,
        cache,
    ):
        return

    # Instructors can always manage services they created.
    if item.created_by_user_id == current_user.id:
        return

    # Otherwise, the service must be assigned to this instructor.
    profile_id = await db.scalar(
        select(InstructorProfileModel.id).where(
            InstructorProfileModel.user_id == current_user.id
        )
    )

    if profile_id is not None:
        assignment_id = await db.scalar(
            select(ConsultancyServiceAssignmentModel.id).where(
                ConsultancyServiceAssignmentModel.service_id == item.id,
                ConsultancyServiceAssignmentModel.instructor_profile_id == profile_id,
            )
        )
        if assignment_id is not None:
            return

    raise AppException(
        code="CONSULTANCY_SERVICE_MANAGE_FORBIDDEN",
        status_code=403,
        detail="You can manage only services created by you or assigned to you.",
    )


@router.get("/services", summary="List active Consultancy services")
async def list_consultancy_services(
    current_user: User = Depends(require_permission("consultancy_service:list")),
    db=Depends(get_db),
):
    result = await db.scalars(
        select(ConsultancyServiceModel)
        .where(
            ConsultancyServiceModel.deleted_at.is_(None),
            ConsultancyServiceModel.is_active.is_(True),
        )
        .order_by(ConsultancyServiceModel.sort_order, ConsultancyServiceModel.name)
    )
    return SuccessEnvelope(statusCode=200, data=await _consultancy_services_with_instructors(result.all(), db))


@router.post("/services", status_code=201, summary="Create a Consultancy service")
async def create_consultancy_service(
    payload: ConsultancyServiceCreate,
    current_user: User = Depends(require_permission("consultancy_service:manage_own")),
    db=Depends(get_db),
):
    existing = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.slug == payload.slug,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if existing:
        raise AppException(code="CONSULTANCY_SERVICE_SLUG_EXISTS", status_code=409, detail="Service slug already exists.")

    item = ConsultancyServiceModel(
        **payload.model_dump(),
        created_by_user_id=current_user.id,
    )
    db.add(item)
    await db.flush()
    return SuccessEnvelope(statusCode=201, data=_consultancy_service_data(item))


@router.patch("/services/{service_id}", summary="Update a Consultancy service")
async def update_consultancy_service(
    service_id: int,
    payload: ConsultancyServiceUpdate,
    current_user: User = Depends(require_permission("consultancy_service:manage_own")),
    db=Depends(get_db),
    rbac_repo=Depends(get_rbac_repo),
    cache=Depends(get_cache_service),
):
    item = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == service_id,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not item:
        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")

    await _assert_consultancy_service_manage_access(item, current_user, db, rbac_repo, cache)

    changes = payload.model_dump(exclude_unset=True)
    if "slug" in changes:
        duplicate = await db.scalar(
            select(ConsultancyServiceModel).where(
                ConsultancyServiceModel.slug == changes["slug"],
                ConsultancyServiceModel.id != service_id,
                ConsultancyServiceModel.deleted_at.is_(None),
            )
        )
        if duplicate:
            raise AppException(code="CONSULTANCY_SERVICE_SLUG_EXISTS", status_code=409, detail="Service slug already exists.")

    for key, value in changes.items():
        setattr(item, key, value)

    await db.flush()
    return SuccessEnvelope(statusCode=200, data=_consultancy_service_data(item))


@router.delete("/services/{service_id}", summary="Archive a Consultancy service")
async def archive_consultancy_service(
    service_id: int,
    current_user: User = Depends(require_permission("consultancy_service:manage_own")),
    db=Depends(get_db),
    rbac_repo=Depends(get_rbac_repo),
    cache=Depends(get_cache_service),
):
    item = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == service_id,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not item:
        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")

    await _assert_consultancy_service_manage_access(item, current_user, db, rbac_repo, cache)

    item.deleted_at = datetime.now(timezone.utc)
    item.is_active = False
    await db.flush()
    return SuccessEnvelope(statusCode=200, data={"archived": True, "service_id": service_id})


# ================= GUIDANCEHUB_SERVICE_ASSIGNMENT_API =================

@router.get("/services/manage", summary="List services manageable by current user")
async def list_manageable_consultancy_services(
    current_user: User = Depends(require_permission("consultancy_service:manage_own")),
    db=Depends(get_db),
    rbac_repo=Depends(get_rbac_repo),
    cache=Depends(get_cache_service),
):
    result = await db.scalars(
        select(ConsultancyServiceModel)
        .where(ConsultancyServiceModel.deleted_at.is_(None))
        .order_by(ConsultancyServiceModel.sort_order, ConsultancyServiceModel.name)
    )
    services = result.all()

    if await _has_permission(current_user, "consultancy_service:manage", rbac_repo, cache):
        visible = services
    else:
        profile_id = await db.scalar(
            select(InstructorProfileModel.id).where(
                InstructorProfileModel.user_id == current_user.id
            )
        )
        assigned_ids = set()
        if profile_id is not None:
            assigned_ids = set(
                (await db.scalars(
                    select(ConsultancyServiceAssignmentModel.service_id).where(
                        ConsultancyServiceAssignmentModel.instructor_profile_id == profile_id
                    )
                )).all()
            )
        visible = [
            item for item in services
            if item.created_by_user_id == current_user.id or item.id in assigned_ids
        ]

    return SuccessEnvelope(
        statusCode=200,
        data=await _consultancy_services_with_instructors(visible, db),
    )


@router.get("/services/{service_id}/assignments", summary="List service instructor assignments")
async def list_consultancy_service_assignments(
    service_id: int,
    current_user: User = Depends(require_permission("consultancy_service:manage")),
    db=Depends(get_db),
):
    service = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == service_id,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not service:
        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")

    result = await db.execute(
        select(
            ConsultancyServiceAssignmentModel.instructor_profile_id,
            InstructorProfileModel.user_id,
            InstructorProfileModel.slug,
            InstructorProfileModel.professional_title,
        )
        .join(
            InstructorProfileModel,
            InstructorProfileModel.id == ConsultancyServiceAssignmentModel.instructor_profile_id,
        )
        .where(ConsultancyServiceAssignmentModel.service_id == service_id)
        .order_by(InstructorProfileModel.id)
    )
    items = [
        {
            "instructor_profile_id": row.instructor_profile_id,
            "user_id": row.user_id,
            "slug": row.slug,
            "professional_title": row.professional_title,
        }
        for row in result.all()
    ]
    return SuccessEnvelope(statusCode=200, data={"items": items, "total": len(items)})


@router.post("/services/{service_id}/assignments", status_code=201, summary="Assign service to instructor")
async def assign_consultancy_service(
    service_id: int,
    payload: ConsultancyServiceAssignmentCreate,
    current_user: User = Depends(require_permission("consultancy_service:manage")),
    db=Depends(get_db),
):
    service = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == service_id,
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not service:
        raise AppException(code="CONSULTANCY_SERVICE_NOT_FOUND", status_code=404, detail="Service not found.")

    profile = await db.scalar(
        select(InstructorProfileModel).where(
            InstructorProfileModel.id == payload.instructor_profile_id
        )
    )
    if not profile:
        raise AppException(code="INSTRUCTOR_PROFILE_NOT_FOUND", status_code=404, detail="Instructor profile not found.")

    existing = await db.scalar(
        select(ConsultancyServiceAssignmentModel).where(
            ConsultancyServiceAssignmentModel.service_id == service_id,
            ConsultancyServiceAssignmentModel.instructor_profile_id == profile.id,
        )
    )
    if existing:
        return SuccessEnvelope(
            statusCode=200,
            data={
                "assigned": True,
                "already_assigned": True,
                "service_id": service_id,
                "instructor_profile_id": profile.id,
            },
        )

    assignment = ConsultancyServiceAssignmentModel(
        service_id=service_id,
        instructor_profile_id=profile.id,
        assigned_by_user_id=current_user.id,
    )
    db.add(assignment)
    await db.flush()
    return SuccessEnvelope(
        statusCode=201,
        data={
            "assigned": True,
            "service_id": service_id,
            "instructor_profile_id": profile.id,
        },
    )


@router.delete("/services/{service_id}/assignments/{instructor_profile_id}", summary="Unassign service from instructor")
async def unassign_consultancy_service(
    service_id: int,
    instructor_profile_id: int,
    current_user: User = Depends(require_permission("consultancy_service:manage")),
    db=Depends(get_db),
):
    assignment = await db.scalar(
        select(ConsultancyServiceAssignmentModel).where(
            ConsultancyServiceAssignmentModel.service_id == service_id,
            ConsultancyServiceAssignmentModel.instructor_profile_id == instructor_profile_id,
        )
    )
    if not assignment:
        raise AppException(code="CONSULTANCY_SERVICE_ASSIGNMENT_NOT_FOUND", status_code=404, detail="Service assignment not found.")

    await db.delete(assignment)
    await db.flush()
    return SuccessEnvelope(
        statusCode=200,
        data={
            "unassigned": True,
            "service_id": service_id,
            "instructor_profile_id": instructor_profile_id,
        },
    )


@router.post("/requests", status_code=201, summary="Submit a student Consultancy request")
async def create_consultancy_request(
    payload: ConsultancyRequestCreate,
    current_user: User = Depends(require_permission("consultancy_request:create")),
    db=Depends(get_db),
):
    service = await db.scalar(
        select(ConsultancyServiceModel).where(
            ConsultancyServiceModel.id == payload.service_id,
            ConsultancyServiceModel.is_active.is_(True),
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )
    if not service:
        raise AppException(code="CONSULTANCY_SERVICE_UNAVAILABLE", status_code=404, detail="Selected Consultancy service is unavailable.")

    item = ConsultancyRequestModel(
        student_id=current_user.id,
        **payload.model_dump(),
        status="submitted",
        history=[{
            "status": "submitted",
            "actor_user_id": current_user.id,
            "at": datetime.now(timezone.utc).isoformat(),
        }],
    )
    db.add(item)
    await db.flush()
    return SuccessEnvelope(statusCode=201, data=_consultancy_request_data(item))




def _validate_consultancy_answers(questions, answers, attachment_count):
    if not isinstance(questions, list) or len(questions) > 30:
        raise HTTPException(422, "Invalid application question configuration.")

    if not isinstance(answers, dict):
        raise HTTPException(422, "Application answers must be an object.")

    allowed_types = {
        "text", "textarea", "long_text", "dropdown", "select",
        "radio", "checkbox", "date", "file",
    }
    known_keys = set()

    for question in questions:
        if not isinstance(question, dict):
            raise HTTPException(422, "Invalid application question.")

        key = question.get("key")
        label = question.get("label")
        qtype = question.get("type")
        required = question.get("required", False)

        if (
            not isinstance(key, str) or not key.strip()
            or len(key) > 100
            or key in known_keys
            or not isinstance(label, str) or not label.strip()
            or qtype not in allowed_types
            or not isinstance(required, bool)
        ):
            raise HTTPException(
                422, "Invalid application question configuration."
            )

        known_keys.add(key)
        value = answers.get(key)

        if qtype == "file":
            if required and attachment_count == 0:
                raise HTTPException(422, f"{label} is required.")
            continue

        if required and (
            value is None or value == "" or value == []
        ):
            raise HTTPException(422, f"{label} is required.")

        if value is None or value == "":
            continue

        if qtype in ("text", "textarea", "long_text"):
            if not isinstance(value, str):
                raise HTTPException(422, f"{label} must be text.")

            if len(value) > (10000 if qtype != "text" else 1000):
                raise HTTPException(422, f"{label} is too long.")

        elif qtype in ("dropdown", "select", "radio", "checkbox"):
            options = question.get("options") or []

            option_values = {
                str(x.get("value", x.get("label", "")))
                if isinstance(x, dict) else str(x)
                for x in options
            }

            if not option_values:
                raise HTTPException(
                    422, f"{label} has no configured options."
                )

            if qtype == "checkbox":
                if not isinstance(value, list):
                    raise HTTPException(422, f"{label} must be a list.")
                values = value
            else:
                values = [value]

            if any(
                not isinstance(x, str) or x not in option_values
                for x in values
            ):
                raise HTTPException(
                    422, f"Invalid option selected for {label}."
                )

        elif qtype == "date":
            if not isinstance(value, str):
                raise HTTPException(422, f"{label} must be a date.")

            try:
                date.fromisoformat(value)
            except ValueError:
                raise HTTPException(
                    422, f"{label} must use YYYY-MM-DD format."
                )

    unknown = set(answers) - known_keys
    if unknown:
        raise HTTPException(
            422, "Answers contain unknown question keys."
        )


def _consultancy_attachment_response(item, attachment_uuid):
    metadata = next(
        (
            x for x in (item.attachments or [])
            if x.get("uuid") == str(attachment_uuid)
        ),
        None,
    )

    if not metadata:
        raise AppException(
            code="CONSULTANCY_ATTACHMENT_NOT_FOUND",
            status_code=404,
            detail="Attachment not found.",
        )

    path = attachment_path(metadata["storage_key"])

    return FileResponse(
        path=str(path),
        media_type=metadata.get("mime_type") or "application/octet-stream",
        filename=Path(
            metadata.get("original_filename") or "attachment"
        ).name,
    )


@router.post(
    "/requests/apply",
    status_code=201,
    summary="Submit a Consultancy application with answers and private attachments",
)
async def submit_consultancy_application(
    service_id: int | None = Form(default=None),
    service_uuid: UUID | None = Form(default=None),
    subject: str = Form(..., min_length=3, max_length=240),
    details: str = Form(..., min_length=10),
    target_country: str | None = Form(default=None, max_length=120),
    target_university: str | None = Form(default=None, max_length=180),
    preferred_timeline: str | None = Form(default=None, max_length=120),
    consultant_profile_id: int | None = Form(default=None),
    consultant_profile_uuid: UUID | None = Form(default=None),
    answers: str = Form(default="{}"),
    files: list[UploadFile] = File(default=[]),
    current_user: User = Depends(
        require_permission("consultancy_request:create")
    ),
    db=Depends(get_db),
):
    if (service_id is None) == (service_uuid is None):
        raise HTTPException(
            422,
            "Provide exactly one of service_id or service_uuid.",
        )

    service_identifier = (
        ConsultancyServiceModel.id == service_id
        if service_id is not None
        else ConsultancyServiceModel.uuid == service_uuid
    )

    service = await db.scalar(
        select(ConsultancyServiceModel).where(
            service_identifier,
            ConsultancyServiceModel.is_active.is_(True),
            ConsultancyServiceModel.deleted_at.is_(None),
        )
    )

    if not service:
        raise AppException(
            code="CONSULTANCY_SERVICE_UNAVAILABLE",
            status_code=404,
            detail="Selected Consultancy service is unavailable.",
        )

    try:
        parsed_answers = json.loads(answers or "{}")
    except (TypeError, ValueError):
        raise HTTPException(422, "Answers must contain valid JSON.")

    if not isinstance(parsed_answers, dict):
        raise HTTPException(422, "Answers must be a JSON object.")

    questions = service.application_questions or []

    valid_uploads = [
        f for f in (files or [])
        if f is not None and f.filename
    ]

    _validate_consultancy_answers(
        questions,
        parsed_answers,
        len(valid_uploads),
    )

    if (
        consultant_profile_id is not None
        and consultant_profile_uuid is not None
    ):
        raise HTTPException(
            422,
            "Provide only one consultant profile identifier.",
        )

    assigned_profile_id = None

    if (
        consultant_profile_id is not None
        or consultant_profile_uuid is not None
    ):
        profile_identifier = (
            InstructorProfileModel.id == consultant_profile_id
            if consultant_profile_id is not None
            else InstructorProfileModel.uuid == consultant_profile_uuid
        )

        profile = await db.scalar(
            select(InstructorProfileModel).where(
                profile_identifier,
                InstructorProfileModel.is_published.is_(True),
            )
        )

        if not profile:
            raise AppException(
                code="CONSULTANT_NOT_AVAILABLE",
                status_code=404,
                detail="Selected Consultant is unavailable.",
            )

        assignment_id = await db.scalar(
            select(ConsultancyServiceAssignmentModel.id).where(
                ConsultancyServiceAssignmentModel.service_id == service.id,
                ConsultancyServiceAssignmentModel.instructor_profile_id
                == profile.id,
            )
        )

        if assignment_id is None:
            raise HTTPException(
                422,
                "Selected Consultant is not assigned to this Consultancy service.",
            )

        assigned_profile_id = profile.id

    saved_files = await save_attachments(
        valid_uploads,
        "consultancy",
    )

    try:
        item = ConsultancyRequestModel(
            student_id=current_user.id,
            service_id=service.id,
            assigned_consultant_profile_id=assigned_profile_id,
            subject=subject.strip(),
            details=details.strip(),
            target_country=target_country,
            target_university=target_university,
            preferred_timeline=preferred_timeline,
            payment_type="paid" if Decimal(service.default_fee or 0) > 0 else "free",
            approved_amount=Decimal(service.default_fee or 0),
            currency=service.currency or "BDT",
            payment_status="unpaid" if Decimal(service.default_fee or 0) > 0 else "not_required",
            question_snapshot=questions,
            application_answers=parsed_answers,
            attachments=saved_files,
            status="submitted",
            history=[{
                "status": "submitted",
                "actor_user_id": current_user.id,
                "at": datetime.now(timezone.utc).isoformat(),
            }],
        )

        db.add(item)
        await db.flush()

    except Exception:
        for metadata in saved_files:
            try:
                attachment_path(
                    metadata["storage_key"]
                ).unlink(missing_ok=True)
            except Exception:
                pass
        raise

    return SuccessEnvelope(
        statusCode=201,
        data=_consultancy_request_data(item),
    )


@router.get(
    "/requests/me/{request_uuid}/attachments/{attachment_uuid}",
    summary="Download an attachment from the student's own Consultancy request",
)
async def download_my_consultancy_attachment(
    request_uuid: UUID,
    attachment_uuid: UUID,
    current_user: User = Depends(
        require_permission("consultancy_request:read_own")
    ),
    db=Depends(get_db),
):
    item = await db.scalar(
        select(ConsultancyRequestModel).where(
            ConsultancyRequestModel.uuid == request_uuid,
            ConsultancyRequestModel.student_id == current_user.id,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
    )

    if not item:
        raise AppException(
            code="CONSULTANCY_REQUEST_NOT_FOUND",
            status_code=404,
            detail="Request not found.",
        )

    return _consultancy_attachment_response(item, attachment_uuid)


@router.get(
    "/requests/assigned/{request_uuid}/attachments/{attachment_uuid}",
    summary="Download an attachment from a case assigned to the current Consultant",
)
async def download_assigned_consultancy_attachment(
    request_uuid: UUID,
    attachment_uuid: UUID,
    current_user: User = Depends(
        require_permission("consultancy_request:read_assigned")
    ),
    db=Depends(get_db),
):
    profile = await db.scalar(
        select(InstructorProfileModel).where(
            InstructorProfileModel.user_id == current_user.id
        )
    )

    item = None

    if profile:
        item = await db.scalar(
            select(ConsultancyRequestModel).where(
                ConsultancyRequestModel.uuid == request_uuid,
                ConsultancyRequestModel.assigned_consultant_profile_id
                == profile.id,
                ConsultancyRequestModel.deleted_at.is_(None),
            )
        )

    if not item:
        raise AppException(
            code="CONSULTANCY_REQUEST_NOT_FOUND",
            status_code=404,
            detail="Assigned case not found.",
        )

    return _consultancy_attachment_response(item, attachment_uuid)


@router.get(
    "/requests/admin/{request_uuid}/attachments/{attachment_uuid}",
    summary="Download an attachment from an administrator-visible Consultancy request",
)
async def download_admin_consultancy_attachment(
    request_uuid: UUID,
    attachment_uuid: UUID,
    current_user: User = Depends(
        require_permission("consultancy_request:list")
    ),
    db=Depends(get_db),
):
    item = await db.scalar(
        select(ConsultancyRequestModel).where(
            ConsultancyRequestModel.uuid == request_uuid,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
    )

    if not item:
        raise AppException(
            code="CONSULTANCY_REQUEST_NOT_FOUND",
            status_code=404,
            detail="Request not found.",
        )

    return _consultancy_attachment_response(item, attachment_uuid)



@router.get("/requests/me", summary="List the current student's Consultancy requests")
async def list_my_consultancy_requests(
    current_user: User = Depends(require_permission("consultancy_request:list_own")),
    db=Depends(get_db),
):
    result = await db.scalars(
        select(ConsultancyRequestModel)
        .where(
            ConsultancyRequestModel.student_id == current_user.id,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
        .order_by(ConsultancyRequestModel.created_at.desc())
    )
    items = result.all()

    service_ids = {item.service_id for item in items}
    profile_ids = {
        item.assigned_consultant_profile_id
        for item in items
        if item.assigned_consultant_profile_id is not None
    }

    service_rows = (
        await db.scalars(
            select(ConsultancyServiceModel).where(
                ConsultancyServiceModel.id.in_(service_ids)
            )
        )
    ).all() if service_ids else []

    profile_rows = (
        await db.scalars(
            select(InstructorProfileModel).where(
                InstructorProfileModel.id.in_(profile_ids)
            )
        )
    ).all() if profile_ids else []

    user_ids = {profile.user_id for profile in profile_rows}
    user_rows = (
        await db.scalars(
            select(UserModel).where(UserModel.id.in_(user_ids))
        )
    ).all() if user_ids else []

    services_by_id = {service.id: service.name for service in service_rows}
    users_by_id = {user.id: user for user in user_rows}

    consultant_names = {}
    for profile in profile_rows:
        user = users_by_id.get(profile.user_id)
        if user is None:
            continue

        name_parts = [
            getattr(user, "first_name", None),
            getattr(user, "last_name", None),
        ]
        display_name = " ".join(
            str(part).strip()
            for part in name_parts
            if part and str(part).strip()
        )
        if not display_name:
            display_name = (
                getattr(user, "username", None)
                or getattr(user, "email", None)
            )

        consultant_names[profile.id] = display_name

    data = []
    for item in items:
        row = _consultancy_request_data(item)
        row["service_name"] = services_by_id.get(item.service_id)
        row["assigned_consultant_name"] = consultant_names.get(
            item.assigned_consultant_profile_id
        )
        data.append(row)

    return SuccessEnvelope(statusCode=200, data=data)


@router.get("/requests/me/{request_uuid}", summary="Read one of the current student's requests")
async def get_my_consultancy_request(
    request_uuid: UUID,
    current_user: User = Depends(require_permission("consultancy_request:read_own")),
    db=Depends(get_db),
):
    item = await db.scalar(
        select(ConsultancyRequestModel).where(
            ConsultancyRequestModel.uuid == request_uuid,
            ConsultancyRequestModel.student_id == current_user.id,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
    )
    if not item:
        raise AppException(code="CONSULTANCY_REQUEST_NOT_FOUND", status_code=404, detail="Request not found.")
    return SuccessEnvelope(statusCode=200, data=_consultancy_request_data(item))


@router.get("/requests/admin", summary="List all Consultancy cases for administrators")
async def list_all_consultancy_requests(
    current_user: User = Depends(require_permission("consultancy_request:list")),
    db=Depends(get_db),
):
    result = await db.scalars(
        select(ConsultancyRequestModel)
        .where(ConsultancyRequestModel.deleted_at.is_(None))
        .order_by(ConsultancyRequestModel.created_at.desc())
    )
    return SuccessEnvelope(statusCode=200, data=[_consultancy_request_data(x) for x in result.all()])


@router.get("/requests/assigned", summary="List cases assigned to the current Consultant")
async def list_assigned_consultancy_requests(
    current_user: User = Depends(require_permission("consultancy_request:list_assigned")),
    db=Depends(get_db),
):
    profile = await db.scalar(
        select(InstructorProfileModel).where(InstructorProfileModel.user_id == current_user.id)
    )
    if not profile:
        raise AppException(code="CONSULTANT_PROFILE_REQUIRED", status_code=403, detail="A Consultant profile is required.")

    result = await db.scalars(
        select(ConsultancyRequestModel)
        .where(
            ConsultancyRequestModel.assigned_consultant_profile_id == profile.id,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
        .order_by(ConsultancyRequestModel.created_at.desc())
    )
    return SuccessEnvelope(statusCode=200, data=[_consultancy_request_data(x) for x in result.all()])


@router.get("/requests/assigned/{request_uuid}", summary="Read a case assigned to the current Consultant")
async def get_assigned_consultancy_request(
    request_uuid: UUID,
    current_user: User = Depends(require_permission("consultancy_request:read_assigned")),
    db=Depends(get_db),
):
    profile = await db.scalar(
        select(InstructorProfileModel).where(InstructorProfileModel.user_id == current_user.id)
    )
    item = None
    if profile:
        item = await db.scalar(
            select(ConsultancyRequestModel).where(
                ConsultancyRequestModel.uuid == request_uuid,
                ConsultancyRequestModel.assigned_consultant_profile_id == profile.id,
                ConsultancyRequestModel.deleted_at.is_(None),
            )
        )
    if not item:
        raise AppException(code="CONSULTANCY_REQUEST_NOT_FOUND", status_code=404, detail="Assigned case not found.")
    return SuccessEnvelope(statusCode=200, data=_consultancy_request_data(item))


@router.patch("/requests/{request_uuid}/assign", summary="Assign a Consultancy case to a Consultant")
async def assign_consultancy_request(
    request_uuid: UUID,
    payload: ConsultancyAssignment,
    current_user: User = Depends(require_permission("consultancy_request:assign")),
    db=Depends(get_db),
):
    item = await db.scalar(
        select(ConsultancyRequestModel).where(
            ConsultancyRequestModel.uuid == request_uuid,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
    )
    if not item:
        raise AppException(code="CONSULTANCY_REQUEST_NOT_FOUND", status_code=404, detail="Request not found.")

    profile = await db.scalar(
        select(InstructorProfileModel).where(
            InstructorProfileModel.id == payload.consultant_profile_id,
            InstructorProfileModel.is_published.is_(True),
        )
    )
    if not profile:
        raise AppException(code="CONSULTANT_NOT_AVAILABLE", status_code=404, detail="Published Consultant profile not found.")

    item.assigned_consultant_profile_id = profile.id
    item.status = "assigned"
    item.status_changed_at = datetime.now(timezone.utc)
    item.updated_by_user_id = current_user.id
    item.history = (item.history or []) + [{
        "status": "assigned",
        "actor_user_id": current_user.id,
        "consultant_profile_id": profile.id,
        "at": datetime.now(timezone.utc).isoformat(),
    }]
    await db.flush()
    return SuccessEnvelope(statusCode=200, data=_consultancy_request_data(item))


async def _apply_consultancy_approval(item, payload, current_user, db):
    if item.status in {"approved", "awaiting_payment", "in_progress", "completed", "rejected", "cancelled"}:
        raise AppException(
            code="CONSULTANCY_REQUEST_NOT_APPROVABLE",
            status_code=409,
            detail=f"Request in status {item.status} cannot be approved.",
        )

    now = datetime.now(timezone.utc)
    item.payment_type = payload.payment_type
    item.currency = payload.currency

    if payload.payment_type == "free":
        item.approved_amount = Decimal("0.00")
        item.payment_status = "not_required"
        item.status = "in_progress"
    else:
        item.approved_amount = payload.approved_amount
        item.payment_status = "unpaid"
        item.status = "awaiting_payment"

    item.status_changed_at = now
    item.updated_by_user_id = current_user.id
    item.history = (item.history or []) + [{
        "status": item.status,
        "decision": "approved",
        "payment_type": item.payment_type,
        "approved_amount": str(item.approved_amount),
        "currency": item.currency,
        "payment_status": item.payment_status,
        "actor_user_id": current_user.id,
        "at": now.isoformat(),
    }]
    await db.flush()
    return SuccessEnvelope(statusCode=200, data=_consultancy_request_data(item))


@router.patch("/requests/admin/{request_uuid}/approve", summary="Approve a Consultancy request as administrator")
async def approve_consultancy_request_admin(
    request_uuid: UUID,
    payload: ConsultancyApproval,
    current_user: User = Depends(require_permission("consultancy_request:list")),
    db=Depends(get_db),
):
    item = await db.scalar(
        select(ConsultancyRequestModel).where(
            ConsultancyRequestModel.uuid == request_uuid,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
    )
    if not item:
        raise AppException(code="CONSULTANCY_REQUEST_NOT_FOUND", status_code=404, detail="Request not found.")
    return await _apply_consultancy_approval(item, payload, current_user, db)


@router.patch("/requests/assigned/{request_uuid}/approve", summary="Approve an assigned Consultancy request")
async def approve_assigned_consultancy_request(
    request_uuid: UUID,
    payload: ConsultancyApproval,
    current_user: User = Depends(require_permission("consultancy_request:update_assigned")),
    db=Depends(get_db),
):
    profile = await db.scalar(
        select(InstructorProfileModel).where(InstructorProfileModel.user_id == current_user.id)
    )
    item = None
    if profile:
        item = await db.scalar(
            select(ConsultancyRequestModel).where(
                ConsultancyRequestModel.uuid == request_uuid,
                ConsultancyRequestModel.assigned_consultant_profile_id == profile.id,
                ConsultancyRequestModel.deleted_at.is_(None),
            )
        )
    if not item:
        raise AppException(code="CONSULTANCY_REQUEST_NOT_FOUND", status_code=404, detail="Assigned case not found.")
    return await _apply_consultancy_approval(item, payload, current_user, db)


@router.patch("/requests/assigned/{request_uuid}/status", summary="Update status of an assigned Consultancy case")
async def update_assigned_consultancy_request(
    request_uuid: UUID,
    payload: ConsultancyCaseStatusUpdate,
    current_user: User = Depends(require_permission("consultancy_request:update_assigned")),
    db=Depends(get_db),
):
    allowed = {
        "assigned": {"reviewing", "awaiting_student", "in_progress", "rejected"},
        "reviewing": {"awaiting_student", "in_progress", "rejected"},
        "awaiting_student": {"in_progress", "rejected"},
        "in_progress": {"awaiting_student", "completed", "rejected"},
    }
    profile = await db.scalar(
        select(InstructorProfileModel).where(InstructorProfileModel.user_id == current_user.id)
    )
    item = None
    if profile:
        item = await db.scalar(
            select(ConsultancyRequestModel).where(
                ConsultancyRequestModel.uuid == request_uuid,
                ConsultancyRequestModel.assigned_consultant_profile_id == profile.id,
                ConsultancyRequestModel.deleted_at.is_(None),
            )
        )
    if not item:
        raise AppException(code="CONSULTANCY_REQUEST_NOT_FOUND", status_code=404, detail="Assigned case not found.")

    if payload.status == "in_progress" and item.payment_type == "paid" and item.payment_status != "paid":
        raise AppException(
            code="CONSULTANCY_PAYMENT_REQUIRED",
            status_code=409,
            detail="Paid Consultancy requests can start only after successful payment verification.",
        )
    if payload.status not in allowed.get(item.status, set()):
        raise AppException(code="INVALID_CONSULTANCY_STATUS_TRANSITION", status_code=409, detail=f"Cannot change status from {item.status} to {payload.status}.")

    item.status = payload.status
    item.status_changed_at = datetime.now(timezone.utc)
    item.updated_by_user_id = current_user.id
    item.history = (item.history or []) + [{
        "status": payload.status,
        "actor_user_id": current_user.id,
        "at": datetime.now(timezone.utc).isoformat(),
    }]
    await db.flush()
    return SuccessEnvelope(statusCode=200, data=_consultancy_request_data(item))

# ================= END GUIDANCEHUB_CASE_API =================



# Consultancy request conversation. Internal admin_note is never exposed here.
async def _get_message_request(db, request_uuid: UUID, current_user: User, scope: str):
    item = await db.scalar(
        select(ConsultancyRequestModel).where(
            ConsultancyRequestModel.uuid == request_uuid,
            ConsultancyRequestModel.deleted_at.is_(None),
        )
    )
    if item is None:
        raise AppException(
            code="CONSULTANCY_REQUEST_NOT_FOUND",
            status_code=404,
            detail="Consultancy request not found.",
        )

    if scope == "student":
        if item.student_id != current_user.id:
            raise AppException(
                code="CONSULTANCY_REQUEST_FORBIDDEN",
                status_code=403,
                detail="You can only access your own Consultancy request.",
            )
    elif scope == "assigned":
        profile = await db.scalar(
            select(InstructorProfileModel).where(
                InstructorProfileModel.user_id == current_user.id
            )
        )
        if (
            profile is None
            or item.assigned_consultant_profile_id != profile.id
        ):
            raise AppException(
                code="CONSULTANCY_REQUEST_FORBIDDEN",
                status_code=403,
                detail="This Consultancy request is not assigned to you.",
            )

    return item


async def _list_request_messages(db, item):
    rows = await db.scalars(
        select(ConsultancyRequestMessageModel)
        .where(ConsultancyRequestMessageModel.request_id == item.id)
        .order_by(
            ConsultancyRequestMessageModel.created_at.asc(),
            ConsultancyRequestMessageModel.id.asc(),
        )
    )
    return [
        {
            "id": row.id,
            "request_uuid": str(item.uuid),
            "sender_user_id": row.sender_user_id,
            "sender_role": row.sender_role,
            "body": row.body,
            "created_at": row.created_at,
        }
        for row in rows.all()
    ]


async def _create_request_message(db, item, current_user, scope, payload):
    body = payload.body.strip()
    if not body:
        raise AppException(
            code="EMPTY_CONSULTANCY_MESSAGE",
            status_code=422,
            detail="Message cannot be empty.",
        )

    row = ConsultancyRequestMessageModel(
        request_id=item.id,
        sender_user_id=current_user.id,
        sender_role="student" if scope == "student" else "staff",
        body=body,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)

    # Resolve notification recipients from the request assignment and RBAC.
    if scope == "student":
        recipient_ids = set()

        if item.assigned_consultant_profile_id is not None:
            instructor_result = await db.execute(
                select(InstructorProfileModel.user_id).where(
                    InstructorProfileModel.id == item.assigned_consultant_profile_id
                )
            )
            instructor_user_id = instructor_result.scalar_one_or_none()
            if instructor_user_id is not None:
                recipient_ids.add(instructor_user_id)

        admin_result = await db.execute(
            select(UserRoleModel.user_id)
            .join(RoleModel, RoleModel.id == UserRoleModel.role_id)
            .where(func.lower(RoleModel.name).in_(("admin", "superadmin")))
        )
        recipient_ids.update(admin_result.scalars().all())

        notification_type = "consultancy.message.student_replied"
        notification_title = "New student reply on Consultancy request"
    else:
        recipient_ids = {item.student_id}
        notification_type = "consultancy.message.staff_replied"
        notification_title = "New reply on your Consultancy request"

    # Never notify the sender; set() also prevents duplicate recipients.
    recipient_ids.discard(current_user.id)

    for recipient_id in recipient_ids:
        try:
            await _queue_and_send(
                recipient_id=recipient_id,
                channels=(
                    NotificationChannel.IN_APP,
                    NotificationChannel.EMAIL,
                      NotificationChannel.WHATSAPP,
                ),
                type=notification_type,
                title=notification_title,
                body=body[:3000],
                payload={
                    "request_uuid": str(item.uuid),
                    "message_id": row.id,
                    "sender_role": row.sender_role,
                },
                dedupe_key=f"consultancy.message:{row.id}:{recipient_id}",
            )
        except Exception:
            # Message persistence must not depend on notification delivery.
            import logging
            logging.getLogger(__name__).exception(
                "Consultancy message notification failed for recipient %s",
                recipient_id,
            )

    return {
        "id": row.id,
        "request_uuid": str(item.uuid),
        "sender_user_id": row.sender_user_id,
        "sender_role": row.sender_role,
        "body": row.body,
        "created_at": row.created_at,
    }


@router.get("/requests/me/{request_uuid}/messages")
async def list_my_consultancy_request_messages(
    request_uuid: UUID,
    current_user: User = Depends(require_permission("consultancy_request:read_own")),
    db=Depends(get_db),
):
    item = await _get_message_request(db, request_uuid, current_user, "student")
    return SuccessEnvelope(
        statusCode=200,
        data=await _list_request_messages(db, item),
    )


@router.post("/requests/me/{request_uuid}/messages", status_code=201)
async def send_my_consultancy_request_message(
    request_uuid: UUID,
    payload: ConsultancyRequestMessageCreate,
    current_user: User = Depends(require_permission("consultancy_request:read_own")),
    db=Depends(get_db),
):
    item = await _get_message_request(db, request_uuid, current_user, "student")
    data = await _create_request_message(
        db, item, current_user, "student", payload
    )
    return SuccessEnvelope(statusCode=201, data=data)


@router.get("/requests/admin/{request_uuid}/messages")
async def list_admin_consultancy_request_messages(
    request_uuid: UUID,
    current_user: User = Depends(require_permission("consultancy_request:list")),
    db=Depends(get_db),
):
    item = await _get_message_request(db, request_uuid, current_user, "admin")
    return SuccessEnvelope(
        statusCode=200,
        data=await _list_request_messages(db, item),
    )


@router.post("/requests/admin/{request_uuid}/messages", status_code=201)
async def send_admin_consultancy_request_message(
    request_uuid: UUID,
    payload: ConsultancyRequestMessageCreate,
    current_user: User = Depends(require_permission("consultancy_request:list")),
    db=Depends(get_db),
):
    item = await _get_message_request(db, request_uuid, current_user, "admin")
    data = await _create_request_message(
        db, item, current_user, "admin", payload
    )
    return SuccessEnvelope(statusCode=201, data=data)


@router.get("/requests/assigned/{request_uuid}/messages")
async def list_assigned_consultancy_request_messages(
    request_uuid: UUID,
    current_user: User = Depends(require_permission("consultancy_request:read_assigned")),
    db=Depends(get_db),
):
    item = await _get_message_request(db, request_uuid, current_user, "assigned")
    return SuccessEnvelope(
        statusCode=200,
        data=await _list_request_messages(db, item),
    )


@router.post("/requests/assigned/{request_uuid}/messages", status_code=201)
async def send_assigned_consultancy_request_message(
    request_uuid: UUID,
    payload: ConsultancyRequestMessageCreate,
    current_user: User = Depends(require_permission("consultancy_request:read_assigned")),
    db=Depends(get_db),
):
    item = await _get_message_request(db, request_uuid, current_user, "assigned")
    data = await _create_request_message(
        db, item, current_user, "assigned", payload
    )
    return SuccessEnvelope(statusCode=201, data=data)
