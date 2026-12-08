from app.modules.course_category.cqrs.command import DeleteCourseCategoryCommand
from app.modules.course_category.cqrs.result import DeleteCourseCategoryResult
from app.modules.course_category.domain.exceptions import CourseCategoryHasChildrenError, CourseCategoryNotFoundError
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class DeleteCourseCategoryUseCase:
    def __init__(self, repo: ICourseCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, command: DeleteCourseCategoryCommand) -> DeleteCourseCategoryResult:
        category = await self.repo.get_by_uuid(command.uuid)
        if not category:
            raise CourseCategoryNotFoundError(f"Category with uuid '{command.uuid}' not found.")

        assert category.id is not None
        children = await self.repo.child_count(category.id)
        if children:
            # The FK is ON DELETE SET NULL, so the children would survive as
            # orphaned roots — silently reshaping the tree. Refuse instead and
            # make the admin move them first.
            plural = "y" if children == 1 else "ies"
            raise CourseCategoryHasChildrenError(
                f"'{category.name}' has {children} subcategor{plural}. Move or delete them first."
            )

        await self.repo.delete(command.uuid)
        return DeleteCourseCategoryResult(category=category)
