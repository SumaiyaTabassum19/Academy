
from app.modules.course.domain.entities import Course
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.domain.interfaces import (
    ICourseAssignmentRepository,
    ICourseRepository,
)


class GetCourseAssignmentsUseCase:
    """Retrieve instructors and teaching assistants assigned to a course."""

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
    ) -> tuple[Course, list, list]:
        course = await self.course_repo.get_by_uuid(course_uuid)

        if course is None or course.id is None:
            raise CourseNotFoundError(
                f"Course with uuid '{course_uuid}' not found."
            )

        instructors, teaching_assistants = (
            await self.assignment_repo.get_assignments(course.id)
        )

        return course, instructors, teaching_assistants
