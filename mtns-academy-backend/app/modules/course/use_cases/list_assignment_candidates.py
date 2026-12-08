
from app.modules.course.domain.interfaces import ICourseAssignmentRepository
from app.modules.user.domain.entities import User


class ListCourseAssignmentCandidatesUseCase:
    """List active users eligible for course instructor and TA assignments."""

    def __init__(
        self,
        assignment_repo: ICourseAssignmentRepository,
    ) -> None:
        self.assignment_repo = assignment_repo

    async def execute(self) -> tuple[list[User], list[User]]:
        instructors = await self.assignment_repo.list_candidates("instructor")
        teaching_assistants = await self.assignment_repo.list_candidates(
            "teaching_assistant"
        )

        return instructors, teaching_assistants
