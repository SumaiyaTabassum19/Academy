from app.modules.course.cqrs.query import GetCourseByUuidQuery
from app.modules.course.domain.entities import Course
from app.modules.course.domain.exceptions import CourseNotFoundError
from app.modules.course.domain.interfaces import ICourseRepository
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class GetCourseUseCase:
    def __init__(self, course_repo: ICourseRepository, category_repo: ICourseCategoryRepository) -> None:
        self.course_repo = course_repo
        self.category_repo = category_repo

    async def by_uuid(self, query: GetCourseByUuidQuery) -> Course:
        course = await self.course_repo.get_by_uuid(query.uuid)
        if not course:
            raise CourseNotFoundError(f"Course with uuid '{query.uuid}' not found.")

        if not course.category_names and course.category_ids:
            cats = [await self.category_repo.get_by_id(cid) for cid in course.category_ids]
            course.category_names = [c.name for c in cats if c]

        return course
