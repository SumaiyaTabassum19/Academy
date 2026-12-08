from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PaginationParams
from app.modules.consultancy.domain.entities import (
    InstructorCandidate,
    InstructorProfile,
)
from app.modules.consultancy.domain.interfaces import IInstructorProfileRepository
from app.modules.consultancy.infrastructure.persistence.mapper import (
    map_profile_to_domain,
    map_profile_to_persistence,
)
from app.modules.consultancy.infrastructure.persistence.models import InstructorProfileModel
from app.modules.user.infrastructure.persistence.models import UserModel
from app.modules.rbac.infrastructure.persistence.models import RoleModel, UserRoleModel


class SQLAlchemyInstructorProfileRepository(IInstructorProfileRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self):
        return (
            select(InstructorProfileModel, UserModel)
            .join(UserModel, UserModel.id == InstructorProfileModel.user_id)
            .where(InstructorProfileModel.deleted_at.is_(None))
        )

    def _apply_search(self, stmt, search: str | None):
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    InstructorProfileModel.professional_title.ilike(term),
                    InstructorProfileModel.organization.ilike(term),
                    InstructorProfileModel.current_position.ilike(term),
                    UserModel.username.ilike(term),
                    UserModel.first_name.ilike(term),
                    UserModel.last_name.ilike(term),
                )
            )
        return stmt

    async def _get_profile(
        self,
        stmt,
    ) -> InstructorProfile | None:
        result = await self.session.execute(stmt)
        row = result.one_or_none()
        if row is None:
            return None
        orm, user = row
        return map_profile_to_domain(orm, user)

    async def get_by_id(self, profile_id: int) -> InstructorProfile | None:
        stmt = self._base_query().where(InstructorProfileModel.id == profile_id)
        return await self._get_profile(stmt)

    async def get_by_user_id(self, user_id: int) -> InstructorProfile | None:
        stmt = self._base_query().where(InstructorProfileModel.user_id == user_id)
        return await self._get_profile(stmt)

    async def is_active_instructor_user(self, user_id: int) -> bool:
        stmt = (
            select(UserModel.id)
            .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
            .join(RoleModel, RoleModel.id == UserRoleModel.role_id)
            .where(
                UserModel.id == user_id,
                UserModel.status == "active",
                UserModel.deleted_at.is_(None),
                RoleModel.name == "instructor",
                RoleModel.deleted_at.is_(None),
            )
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_active_instructor_user_id_by_uuid(
        self,
        user_uuid: str,
    ) -> int | None:
        try:
            parsed_uuid = UUID(user_uuid)
        except (ValueError, TypeError, AttributeError):
            return None

        stmt = (
            select(UserModel.id)
            .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
            .join(RoleModel, RoleModel.id == UserRoleModel.role_id)
            .where(
                UserModel.uuid == parsed_uuid,
                UserModel.status == "active",
                UserModel.deleted_at.is_(None),
                RoleModel.name == "instructor",
                RoleModel.deleted_at.is_(None),
            )
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_active_instructors(
        self,
    ) -> list[InstructorCandidate]:
        stmt = (
            select(
                UserModel.uuid,
                UserModel.username,
                UserModel.first_name,
                UserModel.last_name,
            )
            .join(UserRoleModel, UserRoleModel.user_id == UserModel.id)
            .join(RoleModel, RoleModel.id == UserRoleModel.role_id)
            .where(
                UserModel.status == "active",
                UserModel.deleted_at.is_(None),
                RoleModel.name == "instructor",
                RoleModel.deleted_at.is_(None),
            )
            .distinct()
            .order_by(UserModel.username.asc())
        )
        result = await self.session.execute(stmt)

        return [
            InstructorCandidate(
                uuid=str(user_uuid),
                username=username,
                first_name=first_name,
                last_name=last_name,
            )
            for user_uuid, username, first_name, last_name in result.all()
        ]

    async def profile_identity_in_use(self, user_id: int, slug: str) -> bool:
        stmt = (
            select(InstructorProfileModel.id)
            .where(
                or_(
                    InstructorProfileModel.user_id == user_id,
                    InstructorProfileModel.slug == slug,
                )
            )
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_by_slug(
        self,
        slug: str,
        published_only: bool = True,
    ) -> InstructorProfile | None:
        stmt = self._base_query().where(InstructorProfileModel.slug == slug)

        if published_only:
            stmt = stmt.where(InstructorProfileModel.is_published.is_(True))

        return await self._get_profile(stmt)

    async def create(
        self,
        profile: InstructorProfile,
    ) -> InstructorProfile:
        orm = map_profile_to_persistence(profile)
        self.session.add(orm)
        await self.session.flush()
        await self.session.refresh(orm)

        created = await self.get_by_id(orm.id)
        if created is None:
            raise RuntimeError("Created instructor profile could not be loaded.")
        return created

    async def update(
        self,
        profile: InstructorProfile,
    ) -> InstructorProfile:
        if profile.id is None:
            raise ValueError("Profile ID is required for update.")

        orm = await self.session.get(InstructorProfileModel, profile.id)
        if orm is None or orm.deleted_at is not None:
            raise ValueError("Instructor profile does not exist.")

        updated = map_profile_to_persistence(profile)

        for field in (
            "slug",
            "professional_title",
            "bio",
            "photo_url",
            "years_experience",
            "current_position",
            "organization",
            "specializations",
            "countries",
            "universities",
            "languages",
            "is_featured",
            "is_published",
        ):
            setattr(orm, field, getattr(updated, field))

        await self.session.flush()
        await self.session.refresh(orm)

        result = await self.get_by_id(orm.id)
        if result is None:
            raise RuntimeError("Updated instructor profile could not be loaded.")
        return result

    async def list_public(
        self,
        search: str | None = None,
        country: str | None = None,
        university: str | None = None,
        specialization: str | None = None,
        sort_by: str = "featured",
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[InstructorProfile], int]:
        base = self._base_query().where(
            InstructorProfileModel.is_published.is_(True),
            UserModel.status == "active",
            UserModel.deleted_at.is_(None),
        )
        base = self._apply_search(base, search)

        if country:
            base = base.where(InstructorProfileModel.countries.contains([country]))
        if university:
            base = base.where(InstructorProfileModel.universities.contains([university]))
        if specialization:
            base = base.where(
                InstructorProfileModel.specializations.contains([specialization])
            )

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        if sort_by == "experience":
            ordering = (
                InstructorProfileModel.years_experience.desc(),
                InstructorProfileModel.created_at.desc(),
            )
        elif sort_by == "name":
            ordering = (
                func.lower(UserModel.first_name).asc(),
                func.lower(UserModel.last_name).asc(),
            )
        else:
            ordering = (
                InstructorProfileModel.is_featured.desc(),
                InstructorProfileModel.created_at.desc(),
            )

        stmt = (
            base.order_by(*ordering)
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.execute(stmt)

        profiles = [
            map_profile_to_domain(orm, user)
            for orm, user in result.all()
        ]
        return profiles, total

    async def list_all(
        self,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[InstructorProfile], int]:
        base = self._apply_search(self._base_query(), search)

        count_stmt = select(func.count()).select_from(base.subquery())
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        stmt = (
            base.order_by(InstructorProfileModel.created_at.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.execute(stmt)

        profiles = [
            map_profile_to_domain(orm, user)
            for orm, user in result.all()
        ]
        return profiles, total

    async def soft_delete(self, profile_id: int) -> bool:
        orm = await self.session.get(InstructorProfileModel, profile_id)

        if orm is None or orm.deleted_at is not None:
            return False

        orm.deleted_at = datetime.now(timezone.utc)
        await self.session.flush()
        return True
