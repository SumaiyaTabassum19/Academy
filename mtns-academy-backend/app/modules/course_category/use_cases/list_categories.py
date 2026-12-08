from app.core.pagination import Page
from app.modules.course_category.cqrs.query import ListCourseCategoriesQuery
from app.modules.course_category.cqrs.result import ListCourseCategoriesResult
from app.modules.course_category.domain.entities import CourseCategory
from app.modules.course_category.domain.exceptions import CourseCategoryNotFoundError
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class ListCourseCategoriesUseCase:
    def __init__(self, repo: ICourseCategoryRepository) -> None:
        self.repo = repo

    async def execute(self, query: ListCourseCategoriesQuery) -> ListCourseCategoriesResult:
        parent_id = None
        if query.parent_uuid is not None:
            parent = await self.repo.get_by_uuid(query.parent_uuid)
            if parent is None:
                raise CourseCategoryNotFoundError(f"Category '{query.parent_uuid}' not found.")
            parent_id = parent.id

        items, total = await self.repo.list_all(
            type=query.type, parent_id=parent_id, roots_only=query.roots_only, pagination=query.pagination
        )
        page: Page[CourseCategory] = Page(
            items=items, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListCourseCategoriesResult(page=page)
