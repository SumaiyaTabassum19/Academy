from app.core.pagination import PaginationParams
from app.modules.consultancy.domain.entities import (
    InstructorCandidate,
    InstructorProfile,
)
from app.modules.consultancy.domain.exceptions import (
    InstructorProfileAlreadyExistsError,
    InstructorProfileNotFoundError,
    InvalidInstructorProfileError,
)
from app.modules.consultancy.domain.interfaces import IInstructorProfileRepository


PROFILE_EDITABLE_FIELDS = {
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
}

ADMIN_EDITABLE_FIELDS = PROFILE_EDITABLE_FIELDS | {
    "slug",
    "is_featured",
    "is_published",
}


def validate_profile_updates(updates: dict[str, object]) -> None:
    if (
        "professional_title" in updates
        and (
            not isinstance(updates["professional_title"], str)
            or not updates["professional_title"].strip()
        )
    ):
        raise InvalidInstructorProfileError(
            "Professional title cannot be empty."
        )

    if "years_experience" in updates:
        years = updates["years_experience"]
        if not isinstance(years, int) or isinstance(years, bool) or years < 0:
            raise InvalidInstructorProfileError(
                "Years of experience must be a non-negative integer."
            )

    for field in (
        "specializations",
        "countries",
        "universities",
        "languages",
    ):
        if field in updates:
            value = updates[field]
            if not isinstance(value, list) or not all(
                isinstance(item, str) for item in value
            ):
                raise InvalidInstructorProfileError(
                    f"{field} must be a list of strings."
                )

    if "slug" in updates:
        slug = updates["slug"]
        if not isinstance(slug, str) or not slug.strip():
            raise InvalidInstructorProfileError("Slug cannot be empty.")


class ListPublicInstructorProfilesUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        search: str | None = None,
        country: str | None = None,
        university: str | None = None,
        specialization: str | None = None,
        sort_by: str = "featured",
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[InstructorProfile], int]:
        return await self.repository.list_public(
            search=search,
            country=country,
            university=university,
            specialization=specialization,
            sort_by=sort_by,
            pagination=pagination,
        )


class GetPublicInstructorProfileUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(self, slug: str) -> InstructorProfile:
        profile = await self.repository.get_by_slug(
            slug,
            published_only=True,
        )
        if profile is None:
            raise InstructorProfileNotFoundError(
                "Published instructor profile not found."
            )
        return profile


class GetMyInstructorProfileUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(self, user_id: int) -> InstructorProfile:
        profile = await self.repository.get_by_user_id(user_id)
        if profile is None:
            raise InstructorProfileNotFoundError(
                "Your instructor profile was not found."
            )
        return profile


class ListActiveInstructorCandidatesUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(self) -> list[InstructorCandidate]:
        return await self.repository.list_active_instructors()


class CreateInstructorProfileUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        profile_data: dict[str, object],
        user_uuid: str,
    ) -> InstructorProfile:
        user_id = await self.repository.get_active_instructor_user_id_by_uuid(
            user_uuid
        )
        if user_id is None:
            raise InvalidInstructorProfileError(
                "The selected user must exist, be active, and have the instructor role."
            )

        profile = InstructorProfile(user_id=user_id, **profile_data)

        is_active_instructor = (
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

        validate_profile_updates({
            "professional_title": profile.professional_title,
            "years_experience": profile.years_experience,
            "specializations": profile.specializations,
            "countries": profile.countries,
            "universities": profile.universities,
            "languages": profile.languages,
        })

        return await self.repository.create(profile)


class CreateMyInstructorProfileUseCase:
    """Create a profile for the authenticated active instructor."""

    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        user_id: int,
        profile_data: dict[str, object],
    ) -> InstructorProfile:
        if not await self.repository.is_active_instructor_user(user_id):
            raise InvalidInstructorProfileError(
                "Only an active instructor can create a consultancy profile."
            )

        profile = InstructorProfile(user_id=user_id, **profile_data)

        identity_in_use = await self.repository.profile_identity_in_use(
            user_id,
            profile.slug,
        )
        if identity_in_use:
            raise InstructorProfileAlreadyExistsError(
                "This user already has a profile, or the requested slug is already reserved. "
                "A previously deleted profile is not automatically restored."
            )

        validate_profile_updates({
            "slug": profile.slug,
            "professional_title": profile.professional_title,
            "years_experience": profile.years_experience,
            "specializations": profile.specializations,
            "countries": profile.countries,
            "universities": profile.universities,
            "languages": profile.languages,
        })

        return await self.repository.create(profile)


class UpdateMyInstructorProfileUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        user_id: int,
        updates: dict[str, object],
    ) -> InstructorProfile:
        profile = await self.repository.get_by_user_id(user_id)
        if profile is None:
            raise InstructorProfileNotFoundError(
                "Your instructor profile was not found."
            )

        invalid_fields = set(updates) - PROFILE_EDITABLE_FIELDS
        if invalid_fields:
            raise InvalidInstructorProfileError(
                "You cannot update these fields: "
                + ", ".join(sorted(invalid_fields))
            )

        validate_profile_updates(updates)

        for field, value in updates.items():
            setattr(profile, field, value)

        return await self.repository.update(profile)


class ListInstructorProfilesUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[InstructorProfile], int]:
        return await self.repository.list_all(
            search=search,
            pagination=pagination,
        )


class UpdateInstructorProfileUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        profile_id: int,
        updates: dict[str, object],
    ) -> InstructorProfile:
        profile = await self.repository.get_by_id(profile_id)
        if profile is None:
            raise InstructorProfileNotFoundError(
                "Instructor profile not found."
            )

        invalid_fields = set(updates) - ADMIN_EDITABLE_FIELDS
        if invalid_fields:
            raise InvalidInstructorProfileError(
                "Unsupported profile fields: "
                + ", ".join(sorted(invalid_fields))
            )

        validate_profile_updates(updates)

        if "slug" in updates:
            existing_slug = await self.repository.get_by_slug(
                str(updates["slug"]),
                published_only=False,
            )
            if (
                existing_slug is not None
                and existing_slug.id != profile.id
            ):
                raise InstructorProfileAlreadyExistsError(
                    "This profile slug is already in use."
                )

        for field, value in updates.items():
            setattr(profile, field, value)

        return await self.repository.update(profile)


class DeleteInstructorProfileUseCase:
    def __init__(self, repository: IInstructorProfileRepository) -> None:
        self.repository = repository

    async def execute(self, profile_id: int) -> bool:
        deleted = await self.repository.soft_delete(profile_id)
        if not deleted:
            raise InstructorProfileNotFoundError(
                "Instructor profile not found."
            )
        return True
