from app.core.slugify import unique_slug
from app.modules.course_category.cqrs.command import UpdateCourseCategoryCommand
from app.modules.course_category.cqrs.result import UpdateCourseCategoryResult
from app.modules.course_category.domain.exceptions import CourseCategoryAlreadyExistsError, CourseCategoryNotFoundError
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository

UNSET = "UNSET"


class UpdateCourseCategoryUseCase:
    def __init__(self, repo: ICourseCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, command: UpdateCourseCategoryCommand) -> UpdateCourseCategoryResult:
        category = await self.repo.get_by_uuid(command.uuid)
        if not category:
            raise CourseCategoryNotFoundError(f"Category with uuid '{command.uuid}' not found.")

        if command.name is not None and command.name != category.name:
            conflict = await self.repo.get_by_name(command.name)
            if conflict and conflict.uuid != command.uuid:
                raise CourseCategoryAlreadyExistsError(f"Category '{command.name}' already exists.")
            category.update_name(command.name)
            # The old slug is not kept alive: nothing published links to a
            # category by slug yet. Once the public site does, this becomes a
            # redirect rather than a rename.
            category.slug = await unique_slug(
                command.name, lambda slug: self.repo.slug_taken(slug, excluding_id=category.id)
            )

        if command.description is not None:
            category.update_description(command.description or None)

        if command.type is not None:
            category.type = command.type

        if command.parent_uuid != UNSET:
            parent_id = None
            ancestors: tuple[int, ...] = ()
            if command.parent_uuid is not None:
                parent = await self.repo.get_by_uuid(str(command.parent_uuid))
                if parent is None:
                    raise CourseCategoryNotFoundError(f"Parent category '{command.parent_uuid}' not found.")
                assert parent.id is not None
                parent_id = parent.id
                ancestors = await self.repo.ancestor_ids(parent.id)
            category.reparent(parent_id, ancestors)

        updated = await self.repo.update(category)
        return UpdateCourseCategoryResult(category=updated)
