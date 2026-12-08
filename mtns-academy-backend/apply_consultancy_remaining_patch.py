from pathlib import Path

base = Path("app/modules/consultancy")

# 1. Create profile use case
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

if "is_active_instructor_user(profile.user_id)" not in content:
    assert old in content, "Create use case block not found; no change made"
    content = content.replace(old, new, 1)

path.write_text(content, encoding="utf-8")
print("PATCHED:", path)


# 2. Router HTTP 201
path = base / "api/router.py"
content = path.read_text(encoding="utf-8")

if "from fastapi import APIRouter, Depends, Query, status" not in content:
    old_import = "from fastapi import APIRouter, Depends, Query"
    assert old_import in content, "FastAPI import not found"
    content = content.replace(
        old_import,
        "from fastapi import APIRouter, Depends, Query, status",
        1,
    )

old_route = '''@router.post(
    "/profiles",
    response_model=SuccessEnvelope[InstructorProfileResponse],
'''
new_route = '''@router.post(
    "/profiles",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessEnvelope[InstructorProfileResponse],
'''

if "status_code=status.HTTP_201_CREATED" not in content:
    assert old_route in content, "POST route decorator not found"
    content = content.replace(old_route, new_route, 1)

path.write_text(content, encoding="utf-8")
print("PATCHED:", path)

print("REMAINING PATCHES APPLIED")
