from app.core.pagination import Page
from app.modules.course.cqrs.query import ListCoursesQuery
from app.modules.course.cqrs.result import ListCoursesResult
from app.modules.course.domain.entities import Course, CourseStatus
from app.modules.course.domain.interfaces import ICourseRepository
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class ListCoursesUseCase:
    def __init__(self, course_repo: ICourseRepository, category_repo: ICourseCategoryRepository) -> None:
        self.course_repo = course_repo
        self.category_repo = category_repo

    async def execute(self, query: ListCoursesQuery) -> ListCoursesResult:
        status = CourseStatus(query.status) if query.status else None
        courses, total = await self.course_repo.list_all(
            category_id=query.category_id,
            status=status,
            pagination=query.pagination,
            course_ids=query.course_ids,
        )

        needs_enrichment = any(not c.category_names and c.category_ids for c in courses)
        if needs_enrichment:
            all_cats, _ = await self.category_repo.list_all()
            cat_map = {c.id: c.name for c in all_cats}
            for course in courses:
                if not course.category_names:
                    course.category_names = [cat_map[cid] for cid in course.category_ids if cid in cat_map]

        page: Page[Course] = Page(
            items=courses, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListCoursesResult(page=page)
