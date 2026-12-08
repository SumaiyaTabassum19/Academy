from app.core.slugify import unique_slug
from app.modules.course_category.cqrs.command import CreateCourseCategoryCommand
from app.modules.course_category.cqrs.result import CreateCourseCategoryResult
from app.modules.course_category.domain.entities import CourseCategory
from app.modules.course_category.domain.exceptions import CourseCategoryAlreadyExistsError, CourseCategoryNotFoundError
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class CreateCourseCategoryUseCase:
    def __init__(self, repo: ICourseCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, command: CreateCourseCategoryCommand) -> CreateCourseCategoryResult:
        existing = await self.repo.get_by_name(command.name)
        if existing:
            raise CourseCategoryAlreadyExistsError(f"Category '{command.name}' already exists.")

        parent_id = None
        if command.parent_uuid is not None:
            parent = await self.repo.get_by_uuid(command.parent_uuid)
            if parent is None:
                raise CourseCategoryNotFoundError(f"Parent category '{command.parent_uuid}' not found.")
            parent_id = parent.id

        category = CourseCategory(
            name=command.name,
            slug=await unique_slug(command.name, self.repo.slug_taken),
            type=command.type,
            description=command.description,
            parent_id=parent_id,
        )
        saved = await self.repo.create(category)
        return CreateCourseCategoryResult(category=saved)
