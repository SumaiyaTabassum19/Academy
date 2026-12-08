
from fastapi import APIRouter, Depends, Query, BackgroundTasks
from fastapi import File, HTTPException, Request, UploadFile, status
from pathlib import Path
from datetime import UTC, datetime
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.modules.course.infrastructure.persistence.video_models import CourseVideoAssetModel
from app.modules.course.infrastructure.persistence.video_processing import process_course_video_asset
from uuid import uuid4

from app.core.auth import require_permission
from app.core.authorization import ForbiddenError
from app.core.exceptions import AppException
from app.core.pagination import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    PaginationParams,
)
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope

from app.modules.auth.api.dependencies import (
    get_rbac_repo,
    require_superadmin,
)

from app.modules.course.api.dependencies import (
    get_course_assignment_repo,
    get_course_repo,
    get_course_assignments_use_case,
    get_create_course_use_case,
    get_delete_course_use_case,
    get_get_course_price_use_case,
    get_list_assignment_candidates_use_case,
    get_list_courses_use_case,
    get_replace_course_assignments_use_case,
    get_set_course_price_use_case,
    get_update_course_use_case,
    get_course_query_use_case,
)

from app.modules.course.api.schemas import (
    CourseAssignmentCandidatesResponse,
    CourseAssignmentUserResponse,
    CourseAssignmentsResponse,
    CourseListResponse,
    CoursePriceHistoryResponse,
    CoursePriceResponse,
    CourseResponse,
    CreateCourseRequest,
    ReplaceCourseAssignmentsRequest,
    SetCoursePriceRequest,
    UpdateCourseRequest,
)

from app.modules.course.cqrs.command import (
    CreateCourseCommand,
    DeleteCourseCommand,
    UpdateCourseCommand,
)

from app.modules.course.cqrs.price import (
    GetCoursePriceQuery,
    SetCoursePriceCommand,
)

from app.modules.course.cqrs.query import (
    GetCourseByUuidQuery,
    ListCoursesQuery,
)

from app.modules.course.domain.entities import CourseStatus

from app.modules.course.domain.exceptions import (
    CourseAlreadyExistsError,
    CourseNotFoundError,
    CoursePriceNotFoundError,
    InvalidCourseAssignmentError,
    InvalidCourseCategoryError,
    InvalidCoursePriceError,
    InvalidCourseStatusTransitionError,
)

from app.modules.course.domain.interfaces import (
    ICourseAssignmentRepository,
)

from app.modules.course.use_cases.create_course import (
    CreateCourseUseCase,
)
from app.modules.course.use_cases.delete_course import (
    DeleteCourseUseCase,
)
from app.modules.course.use_cases.get_course import (
    GetCourseUseCase,
)
from app.modules.course.use_cases.get_course_assignments import (
    GetCourseAssignmentsUseCase,
)
from app.modules.course.use_cases.get_course_price import (
    GetCoursePriceUseCase,
)
from app.modules.course.use_cases.list_assignment_candidates import (
    ListCourseAssignmentCandidatesUseCase,
)
from app.modules.course.use_cases.list_courses import (
    ListCoursesUseCase,
)
from app.modules.course.use_cases.replace_course_assignments import (
    ReplaceCourseAssignmentsUseCase,
)
from app.modules.course.use_cases.set_course_price import (
    SetCoursePriceUseCase,
)
from app.modules.course.use_cases.update_course import (
    UpdateCourseUseCase,
)

from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.user.domain.entities import User


router = APIRouter(
    prefix="/courses",
    tags=["courses"],
    route_class=CleanRoute,
)


DOMAIN_TO_APP = {
    InvalidCoursePriceError: ("INVALID_COURSE_PRICE", 422),
    CoursePriceNotFoundError: ("COURSE_PRICE_NOT_FOUND", 404),
    ForbiddenError: ("COURSE_FORBIDDEN", 403),
    CourseAlreadyExistsError: ("COURSE_ALREADY_EXISTS", 409),
    CourseNotFoundError: ("COURSE_NOT_FOUND", 404),
    InvalidCourseCategoryError: ("INVALID_COURSE_CATEGORY", 422),
    InvalidCourseStatusTransitionError: ("INVALID_STATUS_TRANSITION", 422),
    InvalidCourseAssignmentError: ("INVALID_COURSE_ASSIGNMENT", 422),
}


def _map_error(exc: Exception) -> AppException:
    exc_class = type(exc)

    if exc_class in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[exc_class]

        return AppException(
            code=code,
            status_code=status,
            detail=str(exc),
        )

    return AppException(
        code="UNKNOWN_ERROR",
        status_code=500,
        detail=str(exc),
    )


# ============================================================
# Course creation
# ============================================================

@router.post(
    "",
    dependencies=[Depends(require_permission("course:create"))],
    response_model=SuccessEnvelope[CourseResponse],
    status_code=201,
    responses={
        409: {
            "model": ErrorEnvelope,
            "description": "Course name already taken",
        },
        422: {
            "model": ErrorEnvelope,
            "description": "Invalid category",
        },
    },
    summary="Create a course",
)
async def create_course(
    request: CreateCourseRequest,
    use_case: CreateCourseUseCase = Depends(
        get_create_course_use_case
    ),
):
    command = CreateCourseCommand(
        name=request.name,
        category_ids=request.category_ids,
        description=request.description,
        instructor=request.instructor,
        created_by=request.created_by,
        teaching_assistant=request.teaching_assistant,
        content=(
            {"modules": [m.model_dump() for m in request.curriculum]}
            if request.curriculum is not None
            else None
        ),
        duration=request.duration,
        demo_video_url=request.demo_video_url,
        is_published=request.is_published,
        meta=request.meta,
    )

    try:
        result = await use_case.execute(command)

    except (
        CourseAlreadyExistsError,
        InvalidCourseCategoryError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=201,
        data=CourseResponse.from_entity(result.course),
    )


# ============================================================
# Course listing
# ============================================================

@router.get(
    "",
    response_model=SuccessEnvelope[CourseListResponse],
    summary="List courses",
)
async def list_courses(
    category_id: int | None = Query(
        default=None,
        description="Filter by category ID.",
    ),
    status: CourseStatus | None = Query(
        default=None,
        description="Filter by status.",
    ),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
    ),
    user: User = Depends(require_permission("course:list")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
    use_case: ListCoursesUseCase = Depends(
        get_list_courses_use_case
    ),
):
    course_ids = None

    if user.id is None:
        raise ForbiddenError("Authenticated user ID is required.")

    roles = await rbac_repo.get_user_roles(user.id)
    role_names = {role.name for role in roles}

    is_superadmin = (
        user.is_superuser or "superadmin" in role_names
    )

    if not is_superadmin:
        assigned_course_ids = set()

        if "instructor" in role_names:
            instructor_course_ids = (
                await assignment_repo.list_course_ids_for_user(
                    user.id,
                    "instructor",
                )
            )
            assigned_course_ids.update(instructor_course_ids)

        if "teaching_assistant" in role_names:
            ta_course_ids = (
                await assignment_repo.list_course_ids_for_user(
                    user.id,
                    "teaching_assistant",
                )
            )
            assigned_course_ids.update(ta_course_ids)

        if role_names.intersection(
            {"instructor", "teaching_assistant"}
        ):
            course_ids = sorted(assigned_course_ids)

    query = ListCoursesQuery(
        category_id=category_id,
        status=status.value if status else None,
        pagination=PaginationParams(
            offset=offset,
            limit=limit,
        ),
        course_ids=course_ids,
    )

    result = await use_case.execute(query)

    return SuccessEnvelope(
        statusCode=200,
        data=CourseListResponse(
            items=[
                CourseResponse.from_entity(course)
                for course in result.page.items
            ],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


# ============================================================
# Course assignment helpers
# ============================================================

def _assignment_user_response(
    user: User,
) -> CourseAssignmentUserResponse:
    return CourseAssignmentUserResponse(
        uuid=user.uuid,
        first_name=user.first_name,
        last_name=user.last_name,
        username=user.username,
        email=user.email.value,
        status=user.status.value,
    )


# ============================================================
# Assignment candidates
# Keep this static route before /{uuid}
# ============================================================

@router.get(
    "/assignment-candidates",
    dependencies=[Depends(require_superadmin)],
    response_model=SuccessEnvelope[
        CourseAssignmentCandidatesResponse
    ],
    summary="List eligible instructor and teaching assistant candidates",
)
async def list_assignment_candidates(
    use_case: ListCourseAssignmentCandidatesUseCase = Depends(
        get_list_assignment_candidates_use_case
    ),
):
    instructors, teaching_assistants = await use_case.execute()

    data = CourseAssignmentCandidatesResponse(
        instructors=[
            _assignment_user_response(user)
            for user in instructors
        ],
        teaching_assistants=[
            _assignment_user_response(user)
            for user in teaching_assistants
        ],
    )

    return SuccessEnvelope(
        statusCode=200,
        data=data,
    )


# ============================================================
# Get course assignments
# ============================================================

@router.get(
    "/{uuid}/assignments",
    dependencies=[Depends(require_superadmin)],
    response_model=SuccessEnvelope[CourseAssignmentsResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
    },
    summary="Get course instructor and TA assignments",
)
async def get_course_assignments(
    uuid: str,
    use_case: GetCourseAssignmentsUseCase = Depends(
        get_course_assignments_use_case
    ),
):
    try:
        course, instructors, teaching_assistants = (
            await use_case.execute(uuid)
        )

    except CourseNotFoundError as exc:
        raise _map_error(exc) from exc

    data = CourseAssignmentsResponse(
        course_uuid=course.uuid,
        instructors=[
            _assignment_user_response(user)
            for user in instructors
        ],
        teaching_assistants=[
            _assignment_user_response(user)
            for user in teaching_assistants
        ],
    )

    return SuccessEnvelope(
        statusCode=200,
        data=data,
    )


# ============================================================
# Replace course assignments
# ============================================================

@router.put(
    "/{uuid}/assignments",
    response_model=SuccessEnvelope[CourseAssignmentsResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
        422: {
            "model": ErrorEnvelope,
            "description": "Invalid instructor or TA assignment",
        },
    },
    summary="Replace course instructor and TA assignments",
)
async def replace_course_assignments(
    uuid: str,
    request: ReplaceCourseAssignmentsRequest,
    current_user: User = Depends(require_superadmin),
    use_case: ReplaceCourseAssignmentsUseCase = Depends(
        get_replace_course_assignments_use_case
    ),
    get_use_case: GetCourseAssignmentsUseCase = Depends(
        get_course_assignments_use_case
    ),
):
    try:
        await use_case.execute(
            course_uuid=uuid,
            instructor_uuids=request.instructor_uuids,
            teaching_assistant_uuids=request.teaching_assistant_uuids,
            actor=current_user,
        )

        course, instructors, teaching_assistants = (
            await get_use_case.execute(uuid)
        )

    except (
        CourseNotFoundError,
        InvalidCourseAssignmentError,
    ) as exc:
        raise _map_error(exc) from exc

    data = CourseAssignmentsResponse(
        course_uuid=course.uuid,
        instructors=[
            _assignment_user_response(user)
            for user in instructors
        ],
        teaching_assistants=[
            _assignment_user_response(user)
            for user in teaching_assistants
        ],
    )

    return SuccessEnvelope(
        statusCode=200,
        data=data,
    )


# ============================================================
# Get course by UUID
# ============================================================


@router.get(
    "/{uuid}",
    dependencies=[Depends(require_permission("course:read"))],
    response_model=SuccessEnvelope[CourseResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
        403: {
            "model": ErrorEnvelope,
            "description": "Access to this course is forbidden",
        },
    },
    summary="Get a course by UUID",
)
async def get_course(
    uuid: str,
    user: User = Depends(require_permission("course:read")),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(
        get_course_assignment_repo
    ),
    use_case: GetCourseUseCase = Depends(
        get_course_query_use_case
    ),
):
    query = GetCourseByUuidQuery(uuid=uuid)

    try:
        course = await use_case.by_uuid(query)

        if user.id is None:
            raise ForbiddenError("Authenticated user ID is required.")

        roles = await rbac_repo.get_user_roles(user.id)
        role_names = {role.name for role in roles}

        is_superadmin = (
            user.is_superuser or "superadmin" in role_names
        )

        if not is_superadmin:
            if "instructor" in role_names or "teaching_assistant" in role_names:
                assigned_course_ids = set()

                if "instructor" in role_names:
                    instructor_course_ids = (
                        await assignment_repo.list_course_ids_for_user(
                            user.id,
                            "instructor",
                        )
                    )
                    assigned_course_ids.update(instructor_course_ids)

                if "teaching_assistant" in role_names:
                    ta_course_ids = (
                        await assignment_repo.list_course_ids_for_user(
                            user.id,
                            "teaching_assistant",
                        )
                    )
                    assigned_course_ids.update(ta_course_ids)

                if course.id not in assigned_course_ids:
                    raise ForbiddenError(
                        "You are not assigned to this course."
                    )

    except (
        CourseNotFoundError,
        ForbiddenError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=CourseResponse.from_entity(course),
    )


# ============================================================
# Update course
# ============================================================

@router.patch(
    "/{uuid}",
    response_model=SuccessEnvelope[CourseResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
        409: {
            "model": ErrorEnvelope,
            "description": "Name already taken",
        },
        422: {
            "model": ErrorEnvelope,
            "description": "Invalid category or status transition",
        },
    },
    summary="Update a course",
)
async def update_course(
    uuid: str,
    request: UpdateCourseRequest,
    current_user: User = Depends(
        require_permission("course:update")
    ),
    use_case: UpdateCourseUseCase = Depends(
        get_update_course_use_case
    ),
):
    command = UpdateCourseCommand(
        uuid=uuid,
        actor=current_user,
        name=request.name,
        category_ids=request.category_ids,
        description=request.description,
        instructor=request.instructor,
        created_by=request.created_by,
        teaching_assistant=request.teaching_assistant,
        content=(
            {"modules": [m.model_dump() for m in request.curriculum]}
            if request.curriculum is not None
            else None
        ),
        duration=request.duration,
        demo_video_url=request.demo_video_url,
        is_published=request.is_published,
        status=request.status.value if request.status else None,
        meta=request.meta,
    )

    try:
        result = await use_case.execute(command)

    except (
        CourseNotFoundError,
        CourseAlreadyExistsError,
        InvalidCourseCategoryError,
        InvalidCourseStatusTransitionError,
        ForbiddenError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=CourseResponse.from_entity(result.course),
    )


# ============================================================
# Delete course
# ============================================================

@router.delete(
    "/{uuid}",
    response_model=SuccessEnvelope[CourseResponse],
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
    },
    summary="Delete a course",
)
async def delete_course(
    uuid: str,
    current_user: User = Depends(
        require_permission("course:delete")
    ),
    use_case: DeleteCourseUseCase = Depends(
        get_delete_course_use_case
    ),
):
    command = DeleteCourseCommand(
        uuid=uuid,
        actor=current_user,
    )

    try:
        result = await use_case.execute(command)

    except (
        CourseNotFoundError,
        ForbiddenError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=CourseResponse.from_entity(result.course),
    )


# ============================================================
# Set course price
# ============================================================

@router.put(
    "/{uuid}/price",
    response_model=SuccessEnvelope[CoursePriceResponse],
    responses={
        403: {
            "model": ErrorEnvelope,
            "description": "Price modification forbidden",
        },
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
        422: {
            "model": ErrorEnvelope,
            "description": "Invalid price",
        },
    },
    summary="Set the course price",
)
async def set_course_price(
    uuid: str,
    request: SetCoursePriceRequest,
    current_user: User = Depends(
        require_permission("course_price:update")
    ),
    use_case: SetCoursePriceUseCase = Depends(
        get_set_course_price_use_case
    ),
):
    command = SetCoursePriceCommand(
        course_uuid=uuid,
        actor=current_user,
        actual_price=request.actual_price,
        currency=request.currency,
        discount_price=request.discount_price,
        vat_percent=request.vat_percent,
        tax_percent=request.tax_percent,
        service_charge=request.service_charge,
    )

    try:
        result = await use_case.execute(command)

    except (
        CourseNotFoundError,
        InvalidCoursePriceError,
        ForbiddenError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=CoursePriceResponse.from_entity(result.price),
    )



# ============================================================
# Get active course price
# ============================================================

@router.get(
    "/{uuid}/price",
    response_model=SuccessEnvelope[CoursePriceResponse],
    responses={
        403: {
            "model": ErrorEnvelope,
            "description": "Price access forbidden",
        },
        404: {
            "model": ErrorEnvelope,
            "description": "Course or active price not found",
        },
    },
    summary="Get the active course price",
)
async def get_course_price(
    uuid: str,
    current_user: User = Depends(
        require_permission("course_price:read")
    ),
    use_case: GetCoursePriceUseCase = Depends(
        get_get_course_price_use_case
    ),
):
    try:
        result = await use_case.active(
            GetCoursePriceQuery(
                course_uuid=uuid,
                actor=current_user,
            )
        )

    except (
        CourseNotFoundError,
        CoursePriceNotFoundError,
        ForbiddenError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=CoursePriceResponse.from_entity(result.price),
    )


# ============================================================
# Get course price history
# ============================================================

@router.get(
    "/{uuid}/price/history",
    response_model=SuccessEnvelope[CoursePriceHistoryResponse],
    responses={
        403: {
            "model": ErrorEnvelope,
            "description": "Price history access forbidden",
        },
        404: {
            "model": ErrorEnvelope,
            "description": "Course not found",
        },
    },
    summary="Get the course price history",
)
async def get_course_price_history(
    uuid: str,
    current_user: User = Depends(
        require_permission("course_price:read")
    ),
    use_case: GetCoursePriceUseCase = Depends(
        get_get_course_price_use_case
    ),
):
    try:
        result = await use_case.history(
            GetCoursePriceQuery(
                course_uuid=uuid,
                actor=current_user,
            )
        )

    except (
        CourseNotFoundError,
        ForbiddenError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=CoursePriceHistoryResponse(
            items=[
                CoursePriceResponse.from_entity(price)
                for price in result.prices
            ]
        ),
    )


# Course image upload
COURSE_IMAGE_DIR = Path("/app/uploads/courses")
COURSE_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
COURSE_IMAGE_MAX_BYTES = 5 * 1024 * 1024

@router.post(
    "/image",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessEnvelope[dict[str, str]],
    summary="Upload a course image",
    dependencies=[Depends(require_permission("course:create"))],
)
async def upload_course_image(
    request: Request,
    file: UploadFile = File(...),
):
    allowed = {
        ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
        ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
        ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
        ".webp": ("image/webp", b"RIFF"),
    }

    extension = Path(file.filename or "").suffix.lower()
    if extension not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG, PNG and WebP images are allowed.",
        )

    expected_type, signature = allowed[extension]
    if file.content_type != expected_type:
        raise HTTPException(
            status_code=400,
            detail="Image content type does not match its extension.",
        )

    content = await file.read(COURSE_IMAGE_MAX_BYTES + 1)
    await file.close()

    if len(content) > COURSE_IMAGE_MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Course image must not exceed 5 MB.",
        )

    if not content.startswith(signature):
        raise HTTPException(
            status_code=400,
            detail="Invalid image file content.",
        )

    if extension == ".webp" and content[8:12] != b"WEBP":
        raise HTTPException(
            status_code=400,
            detail="Invalid WebP image.",
        )

    filename = f"{uuid4().hex}{extension}"
    (COURSE_IMAGE_DIR / filename).write_bytes(content)

    image_url = (
        f"{str(request.base_url).rstrip('/')}"
        f"/uploads/courses/{filename}"
    )

    return SuccessEnvelope(
        statusCode=201,
        data={"image_url": image_url},
    )

# ============================================================
# Protected course lesson video upload and processing status
# ============================================================

COURSE_VIDEO_ROOT = Path("/app/private_uploads/course-videos")
COURSE_VIDEO_MAX_BYTES = 2 * 1024 * 1024 * 1024


async def _authorize_course_video_management(
    course_uuid: str,
    actor: User,
    course_repo,
    assignment_repo,
    rbac_repo,
):
    if actor.id is None:
        raise HTTPException(status_code=403, detail="Authenticated user ID is required.")

    course = await course_repo.get_by_uuid(course_uuid)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found.")

    is_superadmin = (
        actor.is_superuser
        or await rbac_repo.user_has_role(actor.id, "superadmin")
    )

    assigned_ids = await assignment_repo.list_course_ids_for_user(
        actor.id,
        "instructor",
    )

    is_owner = (
        actor.id == course.created_by
        or actor.id == course.instructor
        or course.id in assigned_ids
    )

    if not (is_superadmin or is_owner):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to manage videos for this course.",
        )

    return course


def _course_contains_lesson(course, lesson_key: str) -> bool:
    content = course.content or {}
    modules = content.get("modules", []) if isinstance(content, dict) else []

    for module in modules:
        if not isinstance(module, dict):
            continue

        for lesson in module.get("classes", []):
            if isinstance(lesson, dict) and str(lesson.get("id")) == lesson_key:
                return True

    return False


@router.post(
    "/{uuid}/lessons/{lesson_key}/video",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=SuccessEnvelope[dict],
    summary="Upload and process a protected course lesson video",
)
async def upload_course_lesson_video(
    uuid: str,
    lesson_key: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("course:update")),
    course_repo=Depends(get_course_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(get_course_assignment_repo),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    course = await _authorize_course_video_management(
        uuid, current_user, course_repo, assignment_repo, rbac_repo
    )

    if not lesson_key or len(lesson_key) > 160:
        raise HTTPException(status_code=422, detail="Invalid lesson key.")

    if not _course_contains_lesson(course, lesson_key):
        raise HTTPException(status_code=404, detail="Lesson not found in this course.")

    original_filename = Path(file.filename or "video").name[:500]
    suffix = Path(original_filename).suffix.lower()

    if not suffix or len(suffix) > 12 or not suffix[1:].isalnum():
        suffix = ".media"

    asset_folder = uuid4().hex
    relative_folder = Path(str(course.id)) / asset_folder
    destination_dir = COURSE_VIDEO_ROOT / relative_folder
    destination_dir.mkdir(parents=True, exist_ok=True)

    source_path = destination_dir / f"source{suffix}"
    total_bytes = 0

    try:
        with source_path.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break

                total_bytes += len(chunk)

                if total_bytes > COURSE_VIDEO_MAX_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="Video file must not exceed 2 GB.",
                    )

                output.write(chunk)

    except Exception:
        source_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()

    if total_bytes == 0:
        source_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded video is empty.")

    asset = CourseVideoAssetModel(
        course_id=course.id,
        lesson_key=lesson_key,
        original_filename=original_filename,
        source_key=str(relative_folder / source_path.name),
        content_type=file.content_type,
        file_size_bytes=total_bytes,
        status="uploaded",
        is_active=False,
        uploaded_by_id=current_user.id,
    )

    db.add(asset)
    await db.flush()
    asset_id = asset.id

    # Commit before scheduling so the independent worker can see the asset.
    await db.commit()

    background_tasks.add_task(process_course_video_asset, asset_id)

    return SuccessEnvelope(
        statusCode=202,
        data={
            "asset_id": asset_id,
            "lesson_key": lesson_key,
            "status": "uploaded",
            "message": "Video uploaded. HLS processing has been queued.",
        },
    )


@router.get(
    "/{uuid}/lessons/{lesson_key}/video",
    response_model=SuccessEnvelope[dict],
    summary="Get lesson video processing status",
)
async def get_course_lesson_video_status(
    uuid: str,
    lesson_key: str,
    current_user: User = Depends(require_permission("course:read")),
    course_repo=Depends(get_course_repo),
    assignment_repo: ICourseAssignmentRepository = Depends(get_course_assignment_repo),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
):
    course = await _authorize_course_video_management(
        uuid, current_user, course_repo, assignment_repo, rbac_repo
    )

    asset = (
        await db.execute(
            select(CourseVideoAssetModel)
            .where(
                CourseVideoAssetModel.course_id == course.id,
                CourseVideoAssetModel.lesson_key == lesson_key,
                CourseVideoAssetModel.deleted_at.is_(None),
            )
            .order_by(CourseVideoAssetModel.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    if asset is None:
        return SuccessEnvelope(
            statusCode=200,
            data={"lesson_key": lesson_key, "status": "not_uploaded"},
        )

    return SuccessEnvelope(
        statusCode=200,
        data={
            "asset_id": asset.id,
            "lesson_key": asset.lesson_key,
            "status": asset.status,
            "is_active": asset.is_active,
            "original_filename": asset.original_filename,
            "file_size_bytes": asset.file_size_bytes,
            "duration_seconds": float(asset.duration_seconds) if asset.duration_seconds is not None else None,
            "width": asset.width,
            "height": asset.height,
            "error_message": asset.error_message,
            "processed_at": asset.processed_at,
        },
    )


