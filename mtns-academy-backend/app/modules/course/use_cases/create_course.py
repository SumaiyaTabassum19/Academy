from app.core.slugify import slugify
from app.modules.course.cqrs.command import CreateCourseCommand
from app.modules.course.cqrs.result import CreateCourseResult
from app.modules.course.domain.entities import Course
from app.modules.course.domain.exceptions import CourseAlreadyExistsError, InvalidCourseCategoryError
from app.modules.course.domain.interfaces import ICourseRepository
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository


class CreateCourseUseCase:
    def __init__(self, course_repo: ICourseRepository, category_repo: ICourseCategoryRepository) -> None:
        self.course_repo = course_repo
        self.category_repo = category_repo

    async def execute(self, command: CreateCourseCommand) -> CreateCourseResult:
        categories = []
        for cid in command.category_ids:
            cat = await self.category_repo.get_by_id(cid)
            if not cat:
                raise InvalidCourseCategoryError(f"Category id '{cid}' does not exist.")
            categories.append(cat)

        slug = slugify(command.name)
        existing = await self.course_repo.get_by_slug(slug)
        if existing:
            raise CourseAlreadyExistsError(f"A course with name '{command.name}' already exists.")

        course = Course(
            name=command.name,
            slug=slug,
            category_ids=command.category_ids,
            category_names=[c.name for c in categories],
            description=command.description,
            instructor=command.instructor,
            created_by=command.created_by,
            teaching_assistant=command.teaching_assistant,
            content=command.content,
            duration=command.duration,
            demo_video_url=command.demo_video_url,
            is_published=command.is_published,
            meta=command.meta,
        )
        saved = await self.course_repo.create(course)
        saved.category_names = [c.name for c in categories]
        return CreateCourseResult(course=saved)
