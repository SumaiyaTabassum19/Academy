
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.course.domain.interfaces import ICourseAssignmentRepository
from app.modules.course.infrastructure.persistence.models import (
    CourseInstructorAssignmentModel,
    CourseModel,
    CourseTeachingAssistantAssignmentModel,
)
from app.modules.rbac.infrastructure.persistence.models import (
    RoleModel,
    UserRoleModel,
)
from app.modules.user.domain.entities import User
from app.modules.user.infrastructure.persistence.mapper import (
    map_to_domain as map_user_to_domain,
)
from app.modules.user.infrastructure.persistence.models import UserModel


class SQLAlchemyCourseAssignmentRepository(ICourseAssignmentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _candidate_query(self, role_name: str):
        return (
            select(UserModel)
            .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
            .join(RoleModel, RoleModel.id == UserRoleModel.role_id)
            .where(
                RoleModel.name == role_name,
                RoleModel.deleted_at.is_(None),
                UserModel.status == "active",
                UserModel.deleted_at.is_(None),
            )
            .distinct()
        )

    async def list_candidates(self, role_name: str) -> list[User]:
        stmt = self._candidate_query(role_name).order_by(
            UserModel.first_name.asc().nulls_last(),
            UserModel.last_name.asc().nulls_last(),
            UserModel.email.asc(),
        )

        result = await self.session.execute(stmt)
        users = result.unique().scalars().all()

        return [map_user_to_domain(user) for user in users]

    async def resolve_candidate_ids(
        self,
        user_uuids: list[str],
        role_name: str,
    ) -> list[int]:
        if not user_uuids:
            return []

        parsed_uuids = [UUID(value) for value in user_uuids]

        stmt = (
            select(UserModel.id)
            .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
            .join(RoleModel, RoleModel.id == UserRoleModel.role_id)
            .where(
                UserModel.uuid.in_(parsed_uuids),
                UserModel.status == "active",
                UserModel.deleted_at.is_(None),
                RoleModel.name == role_name,
                RoleModel.deleted_at.is_(None),
            )
            .distinct()
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_assignments(
        self,
        course_id: int,
    ) -> tuple[list[User], list[User]]:
        instructor_stmt = (
            select(UserModel)
            .join(
                CourseInstructorAssignmentModel,
                CourseInstructorAssignmentModel.instructor_id == UserModel.id,
            )
            .where(
                CourseInstructorAssignmentModel.course_id == course_id,
                CourseInstructorAssignmentModel.deleted_at.is_(None),
                UserModel.deleted_at.is_(None),
            )
            .order_by(UserModel.first_name, UserModel.last_name)
        )

        ta_stmt = (
            select(UserModel)
            .join(
                CourseTeachingAssistantAssignmentModel,
                CourseTeachingAssistantAssignmentModel.teaching_assistant_id
                == UserModel.id,
            )
            .where(
                CourseTeachingAssistantAssignmentModel.course_id == course_id,
                CourseTeachingAssistantAssignmentModel.deleted_at.is_(None),
                UserModel.deleted_at.is_(None),
            )
            .order_by(UserModel.first_name, UserModel.last_name)
        )

        instructor_result = await self.session.execute(instructor_stmt)
        ta_result = await self.session.execute(ta_stmt)

        instructors = instructor_result.unique().scalars().all()
        teaching_assistants = ta_result.unique().scalars().all()

        return (
            [map_user_to_domain(user) for user in instructors],
            [map_user_to_domain(user) for user in teaching_assistants],
        )

    async def replace_assignments(
        self,
        course_id: int,
        instructor_ids: list[int],
        teaching_assistant_ids: list[int],
        assigned_by: int | None,
    ) -> None:
        if len(instructor_ids) != len(set(instructor_ids)):
            raise ValueError("Duplicate instructor IDs are not allowed.")

        if len(teaching_assistant_ids) != len(set(teaching_assistant_ids)):
            raise ValueError("Duplicate teaching assistant IDs are not allowed.")

        course_stmt = select(CourseModel.id).where(
            CourseModel.id == course_id,
            CourseModel.deleted_at.is_(None),
        )
        course_result = await self.session.execute(course_stmt)

        if course_result.scalar_one_or_none() is None:
            raise ValueError("Course not found.")

        await self.session.execute(
            delete(CourseInstructorAssignmentModel).where(
                CourseInstructorAssignmentModel.course_id == course_id
            )
        )

        await self.session.execute(
            delete(CourseTeachingAssistantAssignmentModel).where(
                CourseTeachingAssistantAssignmentModel.course_id == course_id
            )
        )

        instructor_rows = [
            CourseInstructorAssignmentModel(
                course_id=course_id,
                instructor_id=user_id,
                assigned_by=assigned_by,
            )
            for user_id in instructor_ids
        ]

        ta_rows = [
            CourseTeachingAssistantAssignmentModel(
                course_id=course_id,
                teaching_assistant_id=user_id,
                assigned_by=assigned_by,
            )
            for user_id in teaching_assistant_ids
        ]

        self.session.add_all(instructor_rows + ta_rows)
        await self.session.flush()

    async def list_course_ids_for_user(
        self,
        user_id: int,
        role_name: str,
    ) -> list[int]:
        if role_name == "instructor":
            assignment_model = CourseInstructorAssignmentModel
            user_column = assignment_model.instructor_id
        elif role_name == "teaching_assistant":
            assignment_model = CourseTeachingAssistantAssignmentModel
            user_column = assignment_model.teaching_assistant_id
        else:
            return []

        stmt = (
            select(assignment_model.course_id)
            .join(
                CourseModel,
                CourseModel.id == assignment_model.course_id,
            )
            .where(
                user_column == user_id,
                assignment_model.deleted_at.is_(None),
                CourseModel.deleted_at.is_(None),
            )
            .distinct()
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())
