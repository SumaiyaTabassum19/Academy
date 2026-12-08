from pathlib import Path

base = Path("app/modules/consultancy")

# --------------------------------------------------
# 1. Repository interface
# --------------------------------------------------
path = base / "domain/interfaces.py"
content = path.read_text(encoding="utf-8")

anchor = "    async def get_by_user_id(self, user_id: int) -> InstructorProfile | None:\n        pass\n"

addition = anchor + '''
    async def is_active_instructor_user(self, user_id: int) -> bool:
        raise NotImplementedError

    async def profile_identity_in_use(self, user_id: int, slug: str) -> bool:
        raise NotImplementedError
'''

if "async def is_active_instructor_user" not in content:
    assert anchor in content, "Interface insertion point not found"
    content = content.replace(anchor, addition, 1)

path.write_text(content, encoding="utf-8")
print("PATCHED:", path)


# --------------------------------------------------
# 2. SQLAlchemy repository
# --------------------------------------------------
path = base / "infrastructure/persistence/repository.py"
content = path.read_text(encoding="utf-8")

content = content.replace(
    "from sqlalchemy import func, or_, select",
    "from sqlalchemy import func, or_, select",
    1,
)

if "from app.modules.rbac.infrastructure.persistence.models import RoleModel, UserRoleModel" not in content:
    anchor = "from app.modules.user.infrastructure.persistence.models import UserModel\n"
    assert anchor in content, "Repository import insertion point not found"
    content = content.replace(
        anchor,
        anchor + "from app.modules.rbac.infrastructure.persistence.models import RoleModel, UserRoleModel\n",
        1,
    )

anchor = '''    async def get_by_user_id(self, user_id: int) -> InstructorProfile | None:
        stmt = self._base_query().where(InstructorProfileModel.user_id == user_id)
        return await self._get_profile(stmt)
'''

addition = anchor + '''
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
'''

if "async def is_active_instructor_user" not in content:
    assert anchor in content, "Repository method insertion point not found"
    content = content.replace(anchor, addition, 1)

old_public = '''        base = self._base_query().where(
            InstructorProfileModel.is_published.is_(True)
        )
'''
new_public = '''        base = self._base_query().where(
            InstructorProfileModel.is_published.is_(True),
            UserModel.status == "active",
            UserModel.deleted_at.is_(None),
        )
'''

if new_public not in content:
    assert old_public in content, "Public query insertion point not found"
    content = content.replace(old_public, new_public, 1)

path.write_text(content, encoding="utf-8")
print("PATCHED:", path)


# --------------------------------------------------
# 3. Create profile use case
# --------------------------------------------------
path = base / "use_cases/profile_use_cases.py"
content = path.read_text(encoding="utf-8")

old = '''        existing_user_profile = await self.repository.get_by_user_id(
            profile.user_id
        )

        if existing_user_profile is not None:
            raise InstructorProfileAlreadyExistsError(
                "This user already has an instructor profile."
            )

        existing_slug = await self.repository.get_by_slug(
            profile.slug,
            published_only=False,
        )

        if existing_slug is not None:
            raise InstructorProfileAlreadyExistsError(
                "This profile slug is already in use."
            )
'''

new = '''        is_active_instructor = (
            await self.repository.is_active_instructor_user(profile.user_id)
        )

        if not is_active_instructor:
            raise InvalidInstructorProfileError(
                "The selected user must exist, be active, and have the instructor role."
            )

        identity_in_use = await self.repository.profile_identity_in_use(
            profile.user_id,
            profile.slug,
        )

        if identity_in_use:
            raise InstructorProfileAlreadyExistsError(
                "This user already has a profile, or the requested slug is already reserved. "
                "A previously deleted profile is not automatically restored."
            )
'''

if new not in content:
    assert old in content, "Create use case validation block not found"
    content = content.replace(old, new, 1)

path.write_text(content, encoding="utf-8")
print("PATCHED:", path)


# --------------------------------------------------
# 4. Actual HTTP 201 response
# --------------------------------------------------
path = base / "api/router.py"
content = path.read_text(encoding="utf-8")

if "from fastapi import APIRouter, Depends, Query, status" not in content:
    anchor = "from fastapi import APIRouter, Depends, Query\n"
    assert anchor in content, "Router FastAPI import not found"
    content = content.replace(
        anchor,
        "from fastapi import APIRouter, Depends, Query, status\n",
        1,
    )

old = '''@router.post(
    "/profiles",
    response_model=SuccessEnvelope[InstructorProfileResponse],
'''
new = '''@router.post(
    "/profiles",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessEnvelope[InstructorProfileResponse],
'''

if new not in content:
    assert old in content, "POST route decorator insertion point not found"
    content = content.replace(old, new, 1)

path.write_text(content, encoding="utf-8")
print("PATCHED:", path)

print("\\nALL PATCHES APPLIED")
