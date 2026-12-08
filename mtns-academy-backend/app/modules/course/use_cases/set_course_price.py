
from decimal import Decimal

from app.core.authorization import ForbiddenError

from app.modules.course.cqrs.price import (
    CoursePriceResult,
    SetCoursePriceCommand,
)
from app.modules.course.domain.entities import CoursePrice
from app.modules.course.domain.exceptions import (
    CourseNotFoundError,
    InvalidCoursePriceError,
)
from app.modules.course.domain.interfaces import (
    ICourseAssignmentRepository,
    ICoursePriceRepository,
    ICourseRepository,
)
from app.modules.rbac.domain.interfaces import IRbacRepository
from app.modules.user.domain.entities import UserStatus


class SetCoursePriceUseCase:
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

    async def execute(
        self,
        command: SetCoursePriceCommand,
    ) -> CoursePriceResult:
        course = await self.course_repo.get_by_uuid(
            command.course_uuid
        )

        if not course:
            raise CourseNotFoundError(
                f"Course with uuid '{command.course_uuid}' not found."
            )

        actor = command.actor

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
                if "instructor" not in role_names:
                    raise ForbiddenError(
                        "Teaching assistants cannot change course prices."
                    )

                assigned_course_ids = (
                    await self.assignment_repo.list_course_ids_for_user(
                        actor.id,
                        "instructor",
                    )
                )

                if course.id not in assigned_course_ids:
                    raise ForbiddenError(
                        "You are not assigned as an instructor to this course."
                    )

        self._validate(command)

        assert course.id is not None

        price = CoursePrice(
            course_id=course.id,
            currency=command.currency,
            actual_price=command.actual_price,
            discount_price=command.discount_price,
            vat_percent=command.vat_percent,
            tax_percent=command.tax_percent,
            service_charge=command.service_charge,
        )

        saved = await self.price_repo.supersede(
            course.id,
            price,
        )

        return CoursePriceResult(price=saved)

    @staticmethod
    def _validate(
        command: SetCoursePriceCommand,
    ) -> None:
        if command.actual_price < 0:
            raise InvalidCoursePriceError(
                "Price cannot be negative."
            )

        if command.discount_price is not None:
            if command.discount_price < 0:
                raise InvalidCoursePriceError(
                    "Discount price cannot be negative."
                )

            if command.discount_price > command.actual_price:
                raise InvalidCoursePriceError(
                    "Discount price cannot exceed the list price."
                )

        for label, rate in (
            ("VAT", command.vat_percent),
            ("Tax", command.tax_percent),
        ):
            if rate < 0 or rate > Decimal("100"):
                raise InvalidCoursePriceError(
                    f"{label} percent must be between 0 and 100."
                )

        if command.service_charge < 0:
            raise InvalidCoursePriceError(
                "Service charge cannot be negative."
            )
