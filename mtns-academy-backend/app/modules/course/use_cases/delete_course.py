
from app.core.authorization import ForbiddenError

from app.modules.course.cqrs.command import DeleteCourseCommand
from app.modules.course.cqrs.result import DeleteCourseResult
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.domain.interfaces import (
    ICourseRepository,
    ICourseAssignmentRepository,
)
from app.modules.rbac.domain.interfaces import IRbacRepository


class DeleteCourseUseCase:
    def __init__(
        self,
        course_repo: ICourseRepository,
        assignment_repo: ICourseAssignmentRepository,
        rbac_repo: IRbacRepository,
    ) -> None:
        self.course_repo = course_repo
        self.assignment_repo = assignment_repo
        self.rbac_repo = rbac_repo

    async def execute(
        self,
        command: DeleteCourseCommand,
    ) -> DeleteCourseResult:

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

            # Keep legacy instructor ownership for compatibility.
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
                    "You are not authorized to delete this course."
                )

        await self.course_repo.delete(command.uuid)

        return DeleteCourseResult(course=course)
