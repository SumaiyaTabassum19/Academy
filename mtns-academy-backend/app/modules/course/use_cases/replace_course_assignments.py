
from uuid import UUID

from app.modules.course.domain.exceptions import (
    CourseNotFoundError,
    InvalidCourseAssignmentError,
)
from app.modules.course.domain.interfaces import (
    ICourseAssignmentRepository,
    ICourseRepository,
)
from app.modules.user.domain.entities import User


class ReplaceCourseAssignmentsUseCase:
    """Validate and replace all instructor and TA assignments for a course."""

    def __init__(
        self,
        course_repo: ICourseRepository,
        assignment_repo: ICourseAssignmentRepository,
    ) -> None:
        self.course_repo = course_repo
        self.assignment_repo = assignment_repo

    async def execute(
        self,
        course_uuid: str,
        instructor_uuids: list[str],
        teaching_assistant_uuids: list[str],
        actor: User,
    ) -> None:
        course = await self.course_repo.get_by_uuid(course_uuid)

        if course is None or course.id is None:
            raise CourseNotFoundError(
                f"Course with uuid '{course_uuid}' not found."
            )

        if actor.id is None:
            raise InvalidCourseAssignmentError(
                "The assigning user could not be identified."
            )

        if len(instructor_uuids) != len(set(instructor_uuids)):
            raise InvalidCourseAssignmentError(
                "Duplicate instructor UUIDs are not allowed."
            )

        if len(teaching_assistant_uuids) != len(
            set(teaching_assistant_uuids)
        ):
            raise InvalidCourseAssignmentError(
                "Duplicate teaching assistant UUIDs are not allowed."
            )

        try:
            for user_uuid in instructor_uuids + teaching_assistant_uuids:
                UUID(user_uuid)
        except (ValueError, TypeError, AttributeError) as exc:
            raise InvalidCourseAssignmentError(
                "One or more user UUIDs are invalid."
            ) from exc

        instructor_ids = await self.assignment_repo.resolve_candidate_ids(
            instructor_uuids,
            "instructor",
        )

        teaching_assistant_ids = (
            await self.assignment_repo.resolve_candidate_ids(
                teaching_assistant_uuids,
                "teaching_assistant",
            )
        )

        if len(instructor_ids) != len(instructor_uuids):
            raise InvalidCourseAssignmentError(
                "One or more selected instructors are invalid, inactive, "
                "deleted, or do not have the instructor role."
            )

        if len(teaching_assistant_ids) != len(teaching_assistant_uuids):
            raise InvalidCourseAssignmentError(
                "One or more selected teaching assistants are invalid, "
                "inactive, deleted, or do not have the teaching assistant role."
            )

        await self.assignment_repo.replace_assignments(
            course_id=course.id,
            instructor_ids=instructor_ids,
            teaching_assistant_ids=teaching_assistant_ids,
            assigned_by=actor.id,
        )
