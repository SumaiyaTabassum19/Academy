
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import FileResponse
from pathlib import Path
from urllib.parse import quote
import re

from app.core.auth import require_authenticated_user, require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.core.database import get_db
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.course.infrastructure.persistence.video_models import CourseVideoAssetModel
from app.modules.course.infrastructure.persistence.models import CourseModel

from app.modules.course.domain.entities import CourseStatus
from app.modules.course.domain.interfaces import ICourseRepository
from app.modules.course_enrollment.api.dependencies import (
    get_cancel_enrollment_use_case,
    get_course_repo,
    get_enroll_student_use_case,
    get_enrollment_query_use_case,
    get_lesson_access_use_case,
    get_list_enrollments_use_case,
    get_rbac_repo,
    get_update_enrollment_use_case,
    get_user_repo,
)
from app.modules.course_enrollment.api.schemas import (
    CourseProgressResponse,
    EnrollmentListResponse,
    EnrollmentPickerCourseOption,
    EnrollmentPickerOptionsResponse,
    EnrollmentPickerStudentOption,
    EnrollmentResponse,
    EnrollStudentRequest,
    SelfEnrollRequest,
    LessonPlaybackResponse,
    LessonProgressResponse,
    UpdateEnrollmentRequest,
)
from app.modules.course_enrollment.cqrs.command import (
    CancelEnrollmentCommand,
    EnrollStudentCommand,
    UpdateEnrollmentCommand,
)
from app.modules.course_enrollment.cqrs.query import (
    GetEnrollmentByUuidQuery,
    ListEnrollmentsQuery,
)
from app.modules.course_enrollment.domain.entities import (
    EnrollmentStatus,
    PaymentStatus,
    PaymentType,
)
from app.modules.course_enrollment.domain.exceptions import (
    CourseEnrollmentAlreadyExistsError,
    CourseEnrollmentNotFoundError,
    EnrollmentCourseNotFoundError,
    EnrollmentStudentNotFoundError,
    InvalidEnrollmentStatusTransitionError,
    LessonAccessDeniedError,
    LessonNotFoundError,
)
from app.modules.course_enrollment.use_cases.cancel_enrollment import CancelEnrollmentUseCase
from app.modules.course_enrollment.use_cases.enroll_student import EnrollStudentUseCase
from app.modules.course_enrollment.use_cases.get_enrollment import GetEnrollmentUseCase
from app.modules.course_enrollment.use_cases.lesson_access import LessonAccessUseCase
from app.modules.course_enrollment.use_cases.list_enrollments import ListEnrollmentsUseCase
from app.modules.course_enrollment.use_cases.update_enrollment import UpdateEnrollmentUseCase
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.interfaces import IUserRepository


router = APIRouter(
    prefix="/enrollments",
    tags=["enrollments"],
    route_class=CleanRoute,
)


DOMAIN_TO_APP = {
    LessonAccessDeniedError: ("LESSON_ACCESS_DENIED", 403),
    LessonNotFoundError: ("LESSON_NOT_FOUND", 404),
    CourseEnrollmentAlreadyExistsError: ("ENROLLMENT_ALREADY_EXISTS", 409),
    CourseEnrollmentNotFoundError: ("ENROLLMENT_NOT_FOUND", 404),
    EnrollmentCourseNotFoundError: ("ENROLLMENT_COURSE_NOT_FOUND", 422),
    EnrollmentStudentNotFoundError: ("ENROLLMENT_STUDENT_NOT_FOUND", 422),
    InvalidEnrollmentStatusTransitionError: (
        "INVALID_ENROLLMENT_STATUS_TRANSITION",
        422,
    ),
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


# -------------------------------------------------------------------
# Admin enrollment
# -------------------------------------------------------------------

@router.post(
    "",
    dependencies=[Depends(require_permission("course_enrollment:create"))],
    response_model=SuccessEnvelope[EnrollmentResponse],
    status_code=201,
    responses={
        409: {"model": ErrorEnvelope, "description": "Student already enrolled"},
        422: {"model": ErrorEnvelope, "description": "Invalid course or student"},
    },
    summary="Enroll a student in a course",
)
async def enroll_student(
    request: EnrollStudentRequest,
    use_case: EnrollStudentUseCase = Depends(get_enroll_student_use_case),
):
    command = EnrollStudentCommand(
        course_id=request.course_id,
        student_id=request.student_id,
        payment_type=request.payment_type.value,
        promo_used=request.promo_used,
    )

    try:
        result = await use_case.execute(command)
    except (
        CourseEnrollmentAlreadyExistsError,
        EnrollmentCourseNotFoundError,
        EnrollmentStudentNotFoundError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=201,
        data=EnrollmentResponse.from_entity(result.enrollment),
    )


@router.post(
    "/self",
    response_model=SuccessEnvelope[EnrollmentResponse],
    status_code=201,
    responses={
        403: {"model": ErrorEnvelope, "description": "Active student account required"},
        404: {"model": ErrorEnvelope, "description": "Course not available"},
        409: {"model": ErrorEnvelope, "description": "Already enrolled"},
    },
    summary="Enroll myself in a course",
)
async def self_enroll_student(
    request: SelfEnrollRequest,
    current_user: User = Depends(require_authenticated_user),
    use_case: EnrollStudentUseCase = Depends(get_enroll_student_use_case),
    course_repo: ICourseRepository = Depends(get_course_repo),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    if (
        current_user.id is None
        or current_user.status != UserStatus.ACTIVE
        or current_user.deleted_at is not None
    ):
        raise AppException(
            code="ACCOUNT_NOT_ACTIVE",
            status_code=403,
            detail="An active account is required to enroll.",
        )

    is_student = await rbac_repo.user_has_role(
        current_user.id,
        "student",
    )

    if not is_student:
        raise AppException(
            code="STUDENT_ROLE_REQUIRED",
            status_code=403,
            detail="Only student accounts can enroll in courses.",
        )

    course = await course_repo.get_by_uuid(str(request.course_uuid))

    if (
        course is None
        or course.status != CourseStatus.PUBLISHED
        or course.id is None
    ):
        raise AppException(
            code="COURSE_NOT_AVAILABLE",
            status_code=404,
            detail="This course is not available for enrollment.",
        )

    command = EnrollStudentCommand(
        course_id=course.id,
        student_id=current_user.id,
        payment_type=PaymentType.PAID.value,
        promo_used=None,
    )

    try:
        result = await use_case.execute(command)
    except (
        CourseEnrollmentAlreadyExistsError,
        EnrollmentCourseNotFoundError,
        EnrollmentStudentNotFoundError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=201,
        data=EnrollmentResponse.from_entity(result.enrollment),
    )


# -------------------------------------------------------------------
# Student self-enrollment
# -------------------------------------------------------------------

@router.get(
    "/self",
    response_model=SuccessEnvelope[EnrollmentListResponse],
    summary="List my course enrollments",
    description="Returns enrollments belonging only to the authenticated student.",
)
async def list_my_enrollments(
    current_user: User = Depends(require_authenticated_user),
    use_case: ListEnrollmentsUseCase = Depends(get_list_enrollments_use_case),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
    db: AsyncSession = Depends(get_db),
    enrollment_status: EnrollmentStatus | None = Query(default=None),
    payment_status: PaymentStatus | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
):
    if (
        current_user.id is None
        or current_user.status != UserStatus.ACTIVE
        or current_user.deleted_at is not None
    ):
        raise AppException(
            code="ACCOUNT_NOT_ACTIVE",
            status_code=403,
            detail="An active account is required to view enrollments.",
        )

    is_student = await rbac_repo.user_has_role(
        current_user.id,
        "student",
    )

    if not is_student:
        raise AppException(
            code="STUDENT_ROLE_REQUIRED",
            status_code=403,
            detail="Only student accounts can view their enrollments.",
        )

    query = ListEnrollmentsQuery(
        course_id=None,
        student_id=current_user.id,
        enrollment_status=enrollment_status.value if enrollment_status else None,
        payment_status=payment_status.value if payment_status else None,
        pagination=PaginationParams(
            offset=offset,
            limit=limit,
        ),
    )

    result = await use_case.execute(query)

    course_ids = {enrollment.course_id for enrollment in result.page.items}
    course_details = {}

    if course_ids:
        course_result = await db.execute(
            select(CourseModel.id, CourseModel.name, CourseModel.slug).where(
                CourseModel.id.in_(course_ids)
            )
        )
        course_details = {
            course_id: {"course_name": course_name, "course_slug": course_slug}
            for course_id, course_name, course_slug in course_result.all()
        }

    response_items = []
    for enrollment in result.page.items:
        item = EnrollmentResponse.from_entity(enrollment)
        details = course_details.get(enrollment.course_id)
        if details:
            item = item.model_copy(update=details)
        response_items.append(item)

    return SuccessEnvelope(
        statusCode=200,
        data=EnrollmentListResponse(
            items=response_items,
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


# -------------------------------------------------------------------
# Enrollment list
# -------------------------------------------------------------------

@router.get(
    "",
    dependencies=[Depends(require_permission("course_enrollment:list"))],
    response_model=SuccessEnvelope[EnrollmentListResponse],
    summary="List enrollments",
)
async def list_enrollments(
    course_id: int | None = Query(default=None, description="Filter by course ID."),
    student_id: int | None = Query(
        default=None,
        description="Filter by student (user) ID.",
    ),
    enrollment_status: EnrollmentStatus | None = Query(
        default=None,
        description="Filter by enrollment status.",
    ),
    payment_status: PaymentStatus | None = Query(
        default=None,
        description="Filter by payment status.",
    ),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListEnrollmentsUseCase = Depends(get_list_enrollments_use_case),
):
    query = ListEnrollmentsQuery(
        course_id=course_id,
        student_id=student_id,
        enrollment_status=(
            enrollment_status.value if enrollment_status else None
        ),
        payment_status=payment_status.value if payment_status else None,
        pagination=PaginationParams(offset=offset, limit=limit),
    )

    result = await use_case.execute(query)

    return SuccessEnvelope(
        statusCode=200,
        data=EnrollmentListResponse(
            items=[
                EnrollmentResponse.from_entity(enrollment)
                for enrollment in result.page.items
            ],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


# -------------------------------------------------------------------
# Admin enrollment picker
# -------------------------------------------------------------------

@router.get(
    "/picker-options",
    dependencies=[Depends(require_permission("course_enrollment:update"))],
    response_model=SuccessEnvelope[EnrollmentPickerOptionsResponse],
    summary="Get courses and students for the enrollment form",
)
async def enrollment_picker_options(
    course_repo: ICourseRepository = Depends(get_course_repo),
    user_repo: IUserRepository = Depends(get_user_repo),
    rbac_repo: IRbacRepository = Depends(get_rbac_repo),
):
    courses, _ = await course_repo.list_all(
        pagination=PaginationParams(offset=0, limit=MAX_PAGE_SIZE),
    )

    course_options = [
        EnrollmentPickerCourseOption(
            id=course.id,
            uuid=str(course.uuid),
            name=course.name,
            status=course.status.value,
        )
        for course in courses
        if course.id is not None and course.uuid is not None
    ]

    student_role = await rbac_repo.get_role_by_name("student")
    student_options = []

    if student_role is not None and student_role.id is not None:
        student_ids = await rbac_repo.get_user_ids_for_role(student_role.id)

        for student_id in student_ids:
            student = await user_repo.get_by_id(student_id)

            if (
                student is None
                or student.id is None
                or student.uuid is None
                or student.status != UserStatus.ACTIVE
                or student.deleted_at is not None
            ):
                continue

            display_name = " ".join(
                part
                for part in (student.first_name, student.last_name)
                if part
            ).strip()

            if not display_name:
                display_name = student.username

            student_options.append(
                EnrollmentPickerStudentOption(
                    id=student.id,
                    uuid=str(student.uuid),
                    display_name=display_name,
                    email=student.email.value,
                )
            )

    return SuccessEnvelope(
        statusCode=200,
        data=EnrollmentPickerOptionsResponse(
            courses=course_options,
            students=student_options,
        ),
    )


# -------------------------------------------------------------------
# Get enrollment by UUID
# -------------------------------------------------------------------

@router.get(
    "/{uuid}",
    dependencies=[Depends(require_permission("course_enrollment:read"))],
    response_model=SuccessEnvelope[EnrollmentResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Enrollment not found"},
    },
    summary="Get an enrollment by UUID",
)
async def get_enrollment(
    uuid: str,
    use_case: GetEnrollmentUseCase = Depends(get_enrollment_query_use_case),
):
    query = GetEnrollmentByUuidQuery(uuid=uuid)

    try:
        enrollment = await use_case.by_uuid(query)
    except CourseEnrollmentNotFoundError as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=EnrollmentResponse.from_entity(enrollment),
    )


# -------------------------------------------------------------------
# Update enrollment
# -------------------------------------------------------------------

@router.patch(
    "/{uuid}",
    dependencies=[Depends(require_permission("course_enrollment:update"))],
    response_model=SuccessEnvelope[EnrollmentResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Enrollment not found"},
        422: {"model": ErrorEnvelope, "description": "Invalid status transition"},
    },
    summary="Update an enrollment",
)
async def update_enrollment(
    uuid: str,
    request: UpdateEnrollmentRequest,
    use_case: UpdateEnrollmentUseCase = Depends(get_update_enrollment_use_case),
):
    command = UpdateEnrollmentCommand(
        uuid=uuid,
        enrollment_status=(
            request.enrollment_status.value
            if request.enrollment_status
            else None
        ),
        payment_status=(
            request.payment_status.value
            if request.payment_status
            else None
        ),
        payment_type=(
            request.payment_type.value
            if request.payment_type
            else None
        ),
        promo_used=request.promo_used,
    )

    try:
        result = await use_case.execute(command)
    except (
        CourseEnrollmentNotFoundError,
        InvalidEnrollmentStatusTransitionError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=EnrollmentResponse.from_entity(result.enrollment),
    )


# -------------------------------------------------------------------
# Cancel enrollment
# -------------------------------------------------------------------

@router.post(
    "/{uuid}/cancel",
    dependencies=[Depends(require_permission("course_enrollment:cancel"))],
    response_model=SuccessEnvelope[EnrollmentResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Enrollment not found"},
        422: {"model": ErrorEnvelope, "description": "Already cancelled"},
    },
    summary="Cancel an enrollment",
)
async def cancel_enrollment(
    uuid: str,
    use_case: CancelEnrollmentUseCase = Depends(get_cancel_enrollment_use_case),
):
    command = CancelEnrollmentCommand(uuid=uuid)

    try:
        result = await use_case.execute(command)
    except (
        CourseEnrollmentNotFoundError,
        InvalidEnrollmentStatusTransitionError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=EnrollmentResponse.from_entity(result.enrollment),
    )


# -------------------------------------------------------------------
# Lesson progress response helper
# -------------------------------------------------------------------

def _progress_payload(result) -> CourseProgressResponse:
    return CourseProgressResponse(
        enrollment_uuid=result.enrollment_uuid,
        total_lessons=result.total_lessons,
        completed_lessons=result.completed_lessons,
        percent=result.percent,
        lessons=[
            LessonProgressResponse(
                lesson_key=progress.lesson_key,
                status=progress.status.value,
                completed_at=progress.completed_at,
            )
            for progress in result.lessons
        ],
    )


# -------------------------------------------------------------------
# PROTECTED HLS MEDIA DELIVERY
# -------------------------------------------------------------------

PRIVATE_COURSE_VIDEO_ROOT = Path("/app/private_uploads/course-videos")
HLS_SEGMENT_PATTERN = re.compile(r"^segment_\d{5}\.ts$")


async def _authorized_hls_asset(
    course_uuid: str,
    lesson_key: str,
    current_user: User,
    use_case: LessonAccessUseCase,
    course_repo: ICourseRepository,
    db: AsyncSession,
) -> tuple[int, Path]:
    """Authorize the enrolled student and resolve the active HLS asset."""

    assert current_user.id is not None

    try:
        # Re-check active enrollment and payment entitlement on every request.
        await use_case.progress(course_uuid, student_id=current_user.id)
    except (
        LessonAccessDeniedError,
        CourseEnrollmentNotFoundError,
    ) as exc:
        raise _map_error(exc) from exc

    course = await course_repo.get_by_uuid(course_uuid)
    if course is None or course.id is None:
        raise AppException(
            code="COURSE_NOT_FOUND",
            status_code=404,
            detail="Course not found.",
        )

    content = dict(course.content or {})
    modules = content.get("modules")
    lesson_exists = False

    if isinstance(modules, list):
        for module in modules:
            if not isinstance(module, dict):
                continue
            classes = module.get("classes")
            if not isinstance(classes, list):
                continue
            if any(
                isinstance(item, dict) and str(item.get("id")) == lesson_key
                for item in classes
            ):
                lesson_exists = True
                break

    if not lesson_exists:
        raise AppException(
            code="LESSON_NOT_FOUND",
            status_code=404,
            detail="Lesson not found.",
        )

    result = await db.execute(
        select(CourseVideoAssetModel).where(
            CourseVideoAssetModel.course_id == course.id,
            CourseVideoAssetModel.lesson_key == lesson_key,
            CourseVideoAssetModel.status == "ready",
            CourseVideoAssetModel.is_active.is_(True),
            CourseVideoAssetModel.deleted_at.is_(None),
        )
    )
    asset = result.scalar_one_or_none()

    if asset is None or not asset.hls_key:
        raise AppException(
            code="VIDEO_NOT_READY",
            status_code=404,
            detail="Video is not available yet.",
        )

    root = PRIVATE_COURSE_VIDEO_ROOT.resolve()
    playlist = (root / asset.hls_key).resolve()

    if not playlist.is_relative_to(root) or not playlist.is_file():
        raise AppException(
            code="VIDEO_NOT_FOUND",
            status_code=404,
            detail="Video media is unavailable.",
        )

    return course.id, playlist


@router.get(
    "/courses/{course_uuid}/lessons/{lesson_key}/media/manifest",
    summary="Get an authorized HLS manifest",
)
async def protected_hls_manifest(
    course_uuid: str,
    lesson_key: str,
    current_user: User = Depends(require_authenticated_user),
    use_case: LessonAccessUseCase = Depends(get_lesson_access_use_case),
    course_repo: ICourseRepository = Depends(get_course_repo),
    db: AsyncSession = Depends(get_db),
):
    _, playlist = await _authorized_hls_asset(
        course_uuid, lesson_key, current_user, use_case, course_repo, db
    )

    try:
        manifest = playlist.read_text(encoding="utf-8")
    except OSError as exc:
        raise AppException(
            code="VIDEO_MANIFEST_UNAVAILABLE",
            status_code=404,
            detail="Video manifest is unavailable.",
        ) from exc

    segment_base = (
        "/api/course-media/courses/"
        f"{quote(course_uuid, safe='')}/lessons/"
        f"{quote(lesson_key, safe='')}/media/segments/"
    )

    rewritten_lines: list[str] = []

    for line in manifest.splitlines():
        stripped = line.strip()

        if not stripped or stripped.startswith("#"):
            rewritten_lines.append(line)
            continue

        # Only allow the generated HLS segment naming convention.
        filename = Path(stripped).name
        if (
            filename != stripped
            or not HLS_SEGMENT_PATTERN.fullmatch(filename)
        ):
            raise AppException(
                code="INVALID_VIDEO_MANIFEST",
                status_code=500,
                detail="Video manifest contains an unsupported media reference.",
            )

        rewritten_lines.append(segment_base + quote(filename, safe=""))

    return Response(
        content="\n".join(rewritten_lines) + "\n",
        media_type="application/vnd.apple.mpegurl",
        headers={
            "Cache-Control": "private, no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )


@router.get(
    "/courses/{course_uuid}/lessons/{lesson_key}/media/segments/{filename}",
    summary="Stream an authorized HLS segment",
)
async def protected_hls_segment(
    course_uuid: str,
    lesson_key: str,
    filename: str,
    current_user: User = Depends(require_authenticated_user),
    use_case: LessonAccessUseCase = Depends(get_lesson_access_use_case),
    course_repo: ICourseRepository = Depends(get_course_repo),
    db: AsyncSession = Depends(get_db),
):
    if not HLS_SEGMENT_PATTERN.fullmatch(filename):
        raise AppException(
            code="VIDEO_SEGMENT_NOT_FOUND",
            status_code=404,
            detail="Video segment not found.",
        )

    _, playlist = await _authorized_hls_asset(
        course_uuid, lesson_key, current_user, use_case, course_repo, db
    )

    segment = (playlist.parent / filename).resolve()
    playlist_dir = playlist.parent.resolve()

    if not segment.is_relative_to(playlist_dir) or not segment.is_file():
        raise AppException(
            code="VIDEO_SEGMENT_NOT_FOUND",
            status_code=404,
            detail="Video segment not found.",
        )

    return FileResponse(
        path=segment,
        media_type="video/mp2t",
        headers={
            "Cache-Control": "private, no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )

# -------------------------------------------------------------------
# Lesson playback
# -------------------------------------------------------------------

@router.get(
    "/courses/{course_uuid}/lessons/{lesson_key}/playback",
    response_model=SuccessEnvelope[LessonPlaybackResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not entitled to this course"},
        404: {"model": ErrorEnvelope, "description": "Course or lesson not found"},
    },
    summary="Get a playback URL for a lesson",
)
async def lesson_playback(
    course_uuid: str,
    lesson_key: str,
    current_user: User = Depends(require_authenticated_user),
    use_case: LessonAccessUseCase = Depends(get_lesson_access_use_case),
):
    assert current_user.id is not None

    try:
        result = await use_case.playback(
            course_uuid,
            lesson_key,
            student_id=current_user.id,
            viewer_uuid=str(current_user.uuid),
        )
    except (
        LessonAccessDeniedError,
        LessonNotFoundError,
        CourseEnrollmentNotFoundError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=LessonPlaybackResponse(
            lesson_key=result.lesson_key,
            playback_url=result.playback_url,
            expires_at=result.expires_at,
            ttl_seconds=result.ttl_seconds,
        ),
    )


# -------------------------------------------------------------------
# Complete lesson
# -------------------------------------------------------------------

@router.post(
    "/courses/{course_uuid}/lessons/{lesson_key}/complete",
    response_model=SuccessEnvelope[CourseProgressResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not entitled to this course"},
        404: {"model": ErrorEnvelope, "description": "Course or lesson not found"},
    },
    summary="Mark a lesson complete",
)
async def complete_lesson(
    course_uuid: str,
    lesson_key: str,
    current_user: User = Depends(require_authenticated_user),
    use_case: LessonAccessUseCase = Depends(get_lesson_access_use_case),
):
    assert current_user.id is not None

    try:
        result = await use_case.complete_lesson(
            course_uuid,
            lesson_key,
            student_id=current_user.id,
        )
    except (
        LessonAccessDeniedError,
        LessonNotFoundError,
        CourseEnrollmentNotFoundError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=_progress_payload(result),
    )


# -------------------------------------------------------------------
# Course progress
# -------------------------------------------------------------------

@router.get(
    "/courses/{course_uuid}/progress",
    response_model=SuccessEnvelope[CourseProgressResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not entitled to this course"},
    },
    summary="My progress through a course",
)
async def course_progress(
    course_uuid: str,
    current_user: User = Depends(require_authenticated_user),
    use_case: LessonAccessUseCase = Depends(get_lesson_access_use_case),
):
    assert current_user.id is not None

    try:
        result = await use_case.progress(
            course_uuid,
            student_id=current_user.id,
        )
    except (
        LessonAccessDeniedError,
        CourseEnrollmentNotFoundError,
    ) as exc:
        raise _map_error(exc) from exc

    return SuccessEnvelope(
        statusCode=200,
        data=_progress_payload(result),
    )


