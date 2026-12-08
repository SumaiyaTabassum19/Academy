
from app.core.authorization import ForbiddenError
from app.core.slugify import slugify

from app.modules.course.cqrs.command import UpdateCourseCommand
from app.modules.course.cqrs.result import UpdateCourseResult

from app.modules.course.domain.entities import CourseStatus
from app.modules.course.domain.exceptions import (
    CourseAlreadyExistsError,
    CourseNotFoundError,
    InvalidCourseCategoryError,
    InvalidCourseStatusTransitionError,
)
from app.modules.course.domain.interfaces import (
    ICourseRepository,
    ICourseAssignmentRepository,
)

from app.modules.course_category.domain.interfaces import (
    ICourseCategoryRepository,
)

from app.modules.rbac.domain.interfaces import IRbacRepository


class UpdateCourseUseCase:
    def __init__(
        self,
        course_repo: ICourseRepository,
        category_repo: ICourseCategoryRepository,
        assignment_repo: ICourseAssignmentRepository,
        rbac_repo: IRbacRepository,
    ) -> None:
        self.course_repo = course_repo
        self.category_repo = category_repo
        self.assignment_repo = assignment_repo
        self.rbac_repo = rbac_repo

    async def execute(
        self,
        command: UpdateCourseCommand,
    ) -> UpdateCourseResult:

        course = await self.course_repo.get_by_uuid(command.uuid)

        if not course:
            raise CourseNotFoundError(
                f"Course with uuid '{command.uuid}' not found."
            )

        actor = command.actor

        if actor is not None:
            if actor.id is None:
                raise ForbiddenError(
                    "Authenticated user ID is required."
                )

            is_superadmin = (
                actor.is_superuser
                or await self.rbac_repo.user_has_role(
                    actor.id,
                    "superadmin",
                )
            )

            is_creator = actor.id == course.created_by

            # Legacy instructor ownership is retained for compatibility.
            is_legacy_instructor = actor.id == course.instructor

            assigned_instructor_ids = (
                await self.assignment_repo.list_course_ids_for_user(
                    actor.id,
                    "instructor",
                )
            )

            is_assigned_instructor = (
                course.id in assigned_instructor_ids
            )

            if not (
                is_superadmin
                or is_creator
                or is_legacy_instructor
                or is_assigned_instructor
            ):
                raise ForbiddenError(
                    "You are not authorized to update this course."
                )

        if command.category_ids is not None:
            categories = []

            for cid in command.category_ids:
                cat = await self.category_repo.get_by_id(cid)

                if not cat:
                    raise InvalidCourseCategoryError(
                        f"Category id '{cid}' does not exist."
                    )

                categories.append(cat)

            course.category_ids = list(command.category_ids)
            course.category_names = [
                category.name for category in categories
            ]

        if command.name is not None and command.name != course.name:
            new_slug = slugify(command.name)

            conflict = await self.course_repo.get_by_slug(new_slug)

            if conflict and conflict.uuid != command.uuid:
                raise CourseAlreadyExistsError(
                    f"A course with name '{command.name}' already exists."
                )

            course.name = command.name
            course.slug = new_slug

        if command.description is not None:
            course.description = command.description or None

        if command.instructor is not None:
            course.instructor = command.instructor

        if command.created_by is not None:
            course.created_by = command.created_by

        if command.teaching_assistant is not None:
            course.teaching_assistant = command.teaching_assistant

        if command.content is not None:
            course.content = command.content

        if command.duration is not None:
            course.duration = command.duration

        if command.demo_video_url is not None:
            course.demo_video_url = command.demo_video_url or None

        if command.is_published is not None:
            course.is_published = command.is_published

        if command.meta is not None:
            course.meta = command.meta

        if command.status is not None:
            new_status = CourseStatus(command.status)

            try:
                if new_status == CourseStatus.PUBLISHED:
                    course.publish()

                elif new_status == CourseStatus.ARCHIVED:
                    course.archive()

                elif new_status == CourseStatus.DRAFT:
                    course.revert_to_draft()

            except ValueError as exc:
                raise InvalidCourseStatusTransitionError(
                    str(exc)
                ) from exc

        updated = await self.course_repo.update(course)

        if not updated.category_names and updated.category_ids:
            categories = [
                await self.category_repo.get_by_id(cid)
                for cid in updated.category_ids
            ]

            updated.category_names = [
                category.name
                for category in categories
                if category
            ]

        return UpdateCourseResult(course=updated)
