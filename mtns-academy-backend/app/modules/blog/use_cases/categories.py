"""Blog taxonomy. Mirrors the course-category tree deliberately — see the note
in `domain/entities.py` for why the two are not one shared table."""

from app.core.pagination import Page
from app.core.slugify import unique_slug
from app.modules.blog.cqrs.command import (
    UNSET,
    CreateBlogCategoryCommand,
    DeleteBlogCategoryCommand,
    UpdateBlogCategoryCommand,
)
from app.modules.blog.cqrs.query import ListBlogCategoriesQuery
from app.modules.blog.cqrs.result import BlogCategoryResult, ListBlogCategoriesResult
from app.modules.blog.domain.entities import BlogCategory
from app.modules.blog.domain.exceptions import (
    BlogCategoryAlreadyExistsError,
    BlogCategoryHasChildrenError,
    BlogCategoryNotFoundError,
)
from app.modules.blog.domain.interfaces import IBlogCategoryRepository


class CreateBlogCategoryUseCase:
    def __init__(self, repo: IBlogCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, command: CreateBlogCategoryCommand) -> BlogCategoryResult:
        if await self.repo.get_by_name(command.name):
            raise BlogCategoryAlreadyExistsError(f"Category '{command.name}' already exists.")

        parent_id = None
        if command.parent_uuid is not None:
            parent = await self.repo.get_by_uuid(command.parent_uuid)
            if parent is None:
                raise BlogCategoryNotFoundError(f"Parent category '{command.parent_uuid}' not found.")
            parent_id = parent.id

        saved = await self.repo.create(
            BlogCategory(
                name=command.name,
                slug=await unique_slug(command.name, self.repo.slug_taken),
                description=command.description,
                parent_id=parent_id,
            )
        )
        return BlogCategoryResult(category=saved)


class UpdateBlogCategoryUseCase:
    def __init__(self, repo: IBlogCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, command: UpdateBlogCategoryCommand) -> BlogCategoryResult:
        category = await self.repo.get_by_uuid(command.uuid)
        if category is None:
            raise BlogCategoryNotFoundError(f"Category '{command.uuid}' not found.")

        if command.name is not None and command.name != category.name:
            conflict = await self.repo.get_by_name(command.name)
            if conflict and conflict.uuid != command.uuid:
                raise BlogCategoryAlreadyExistsError(f"Category '{command.name}' already exists.")
            category.name = command.name
            category.slug = await unique_slug(
                command.name, lambda slug: self.repo.slug_taken(slug, excluding_id=category.id)
            )

        if command.description is not None:
            category.description = command.description or None

        if command.parent_uuid != UNSET:
            parent_id = None
            ancestors: tuple[int, ...] = ()
            if command.parent_uuid is not None:
                parent = await self.repo.get_by_uuid(str(command.parent_uuid))
                if parent is None:
                    raise BlogCategoryNotFoundError(f"Parent category '{command.parent_uuid}' not found.")
                assert parent.id is not None
                parent_id = parent.id
                ancestors = await self.repo.ancestor_ids(parent.id)
            category.reparent(parent_id, ancestors)

        return BlogCategoryResult(category=await self.repo.update(category))


class DeleteBlogCategoryUseCase:
    def __init__(self, repo: IBlogCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, command: DeleteBlogCategoryCommand) -> BlogCategoryResult:
        category = await self.repo.get_by_uuid(command.uuid)
        if category is None:
            raise BlogCategoryNotFoundError(f"Category '{command.uuid}' not found.")

        assert category.id is not None
        children = await self.repo.child_count(category.id)
        if children:
            plural = "y" if children == 1 else "ies"
            raise BlogCategoryHasChildrenError(
                f"'{category.name}' has {children} subcategor{plural}. Move or delete them first."
            )

        # Posts are not deleted with the category — the map row goes, the post
        # stays. A category is a label, not an owner.
        await self.repo.delete(command.uuid)
        return BlogCategoryResult(category=category)


class ListBlogCategoriesUseCase:
    def __init__(self, repo: IBlogCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, query: ListBlogCategoriesQuery) -> ListBlogCategoriesResult:
        items, total = await self.repo.list_all(roots_only=query.roots_only, pagination=query.pagination)
        page: Page[BlogCategory] = Page(
            items=items, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListBlogCategoriesResult(page=page)
