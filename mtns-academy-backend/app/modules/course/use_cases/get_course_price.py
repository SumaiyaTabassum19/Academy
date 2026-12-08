
from app.core.authorization import ForbiddenError

from app.modules.course.cqrs.price import (
    CoursePriceHistoryResult,
    CoursePriceResult,
    GetCoursePriceQuery,
)
from app.modules.course.domain.exceptions import (
    CourseNotFoundError,
    CoursePriceNotFoundError,
)
from app.modules.course.domain.interfaces import (
    ICourseAssignmentRepository,
    ICoursePriceRepository,
    ICourseRepository,
)
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.user.domain.entities import User, UserStatus


class GetCoursePriceUseCase:
    def __init__(
        self,
        course_repo: ICourseRepository,
        price_repo: ICoursePriceRepository,
        assignment_repo: ICourseAssignmentRepository,
        rbac_repo: IRbacRepository,
    ) -> None:
        self.course_repo = course_repo
        self.price_repo = price_repo
        self.assignment_repo = assignment_repo
        self.rbac_repo = rbac_repo

    async def _course_id(
        self,
        course_uuid: str,
        actor: User,
    ) -> int:
        course = await self.course_repo.get_by_uuid(course_uuid)

        if not course:
            raise CourseNotFoundError(
                f"Course with uuid '{course_uuid}' not found."
            )

        if (
            actor.id is None
            or actor.deleted_at is not None
            or actor.status != UserStatus.ACTIVE
        ):
            raise ForbiddenError("Active user access required.")

        roles = await self.rbac_repo.get_user_roles(actor.id)
        role_names = {role.name for role in roles}

        is_superadmin = (
            actor.is_superuser or "superadmin" in role_names
        )

        if not is_superadmin:
            has_scoped_role = bool(
                role_names.intersection(
                    {"instructor", "teaching_assistant"}
                )
            )

            if has_scoped_role:
                assigned_course_ids = set()

                if "instructor" in role_names:
                    assigned_course_ids.update(
                        await self.assignment_repo.list_course_ids_for_user(
                            actor.id,
                            "instructor",
                        )
                    )

                if "teaching_assistant" in role_names:
                    assigned_course_ids.update(
                        await self.assignment_repo.list_course_ids_for_user(
                            actor.id,
                            "teaching_assistant",
                        )
                    )

                if course.id not in assigned_course_ids:
                    raise ForbiddenError(
                        "You are not assigned to this course."
                    )

        assert course.id is not None
        return course.id

    async def active(
        self,
        query: GetCoursePriceQuery,
    ) -> CoursePriceResult:
        course_id = await self._course_id(
            query.course_uuid,
            query.actor,
        )

        price = await self.price_repo.get_active_for_course(course_id)

        if price is None:
            raise CoursePriceNotFoundError(
                "This course has no active price."
            )

        return CoursePriceResult(price=price)

    async def history(
        self,
        query: GetCoursePriceQuery,
    ) -> CoursePriceHistoryResult:
        course_id = await self._course_id(
            query.course_uuid,
            query.actor,
        )

        prices = await self.price_repo.list_for_course(course_id)

        return CoursePriceHistoryResult(prices=prices)
