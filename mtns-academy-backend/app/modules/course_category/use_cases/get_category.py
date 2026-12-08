from app.modules.course_category.cqrs.query import GetCourseCategoryByUuidQuery
from app.modules.course_category.domain.entities import CourseCategory
from app.modules.course_category.domain.exceptions import CourseCategoryNotFoundError
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class GetCourseCategoryUseCase:
    def __init__(self, repo: ICourseCategoryRepository) -> None:
        self.repo = repo

    async def by_uuid(self, query: GetCourseCategoryByUuidQuery) -> CourseCategory:
        category = await self.repo.get_by_uuid(query.uuid)
        if not category:
            raise CourseCategoryNotFoundError(f"Category with uuid '{query.uuid}' not found.")
        return category
