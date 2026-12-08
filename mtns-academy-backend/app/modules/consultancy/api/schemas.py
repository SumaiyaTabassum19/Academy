from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PaginatedResponse
from app.modules.consultancy.domain.entities import InstructorProfile


class ProfileCreateRequest(BaseModel):
    user_uuid: UUID
    slug: str = Field(min_length=2, max_length=180)
    professional_title: str = Field(min_length=2, max_length=180)

    bio: str | None = None
    photo_url: str | None = Field(default=None, max_length=1000)
    years_experience: int = Field(default=0, ge=0)
    current_position: str | None = Field(default=None, max_length=180)
    organization: str | None = Field(default=None, max_length=180)

    specializations: list[str] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=list)
    universities: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    def to_profile_data(self) -> dict[str, object]:
        return self.model_dump(exclude={"user_uuid"})


class MyProfileCreateRequest(BaseModel):
    """Create request for the authenticated instructor; user identity is server-controlled."""

    slug: str = Field(min_length=2, max_length=180)
    professional_title: str = Field(min_length=2, max_length=180)

    bio: str | None = None
    photo_url: str | None = Field(default=None, max_length=1000)
    years_experience: int = Field(default=0, ge=0)
    current_position: str | None = Field(default=None, max_length=180)
    organization: str | None = Field(default=None, max_length=180)

    specializations: list[str] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=list)
    universities: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    def to_profile_data(self) -> dict[str, object]:
        return self.model_dump()


class InstructorCandidateResponse(BaseModel):
    uuid: str
    username: str
    display_name: str

    @classmethod
    def from_entity(cls, candidate):
        return cls(
            uuid=candidate.uuid,
            username=candidate.username,
            display_name=candidate.display_name,
        )


class ProfileUpdateRequest(BaseModel):
    professional_title: str | None = Field(default=None, min_length=2, max_length=180)
    bio: str | None = None
    photo_url: str | None = Field(default=None, max_length=1000)
    years_experience: int | None = Field(default=None, ge=0)
    current_position: str | None = Field(default=None, max_length=180)
    organization: str | None = Field(default=None, max_length=180)

    specializations: list[str] | None = None
    countries: list[str] | None = None
    universities: list[str] | None = None
    languages: list[str] | None = None

    def to_updates(self) -> dict[str, object]:
        return self.model_dump(exclude_unset=True)


class AdminProfileUpdateRequest(ProfileUpdateRequest):
    slug: str | None = Field(default=None, min_length=2, max_length=180)
    is_featured: bool | None = None
    is_published: bool | None = None


class PublicInstructorProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    uuid: str
    display_name: str
    professional_title: str
    bio: str | None = None
    photo_url: str | None = None
    years_experience: int
    current_position: str | None = None
    organization: str | None = None

    specializations: list[str]
    countries: list[str]
    universities: list[str]
    languages: list[str]

    is_featured: bool
    services: list[dict[str, object]] = Field(default_factory=list)

    @classmethod
    def from_entity(
        cls,
        profile: InstructorProfile,
        services: list[dict[str, object]] | None = None,
    ) -> "PublicInstructorProfileResponse":
        return cls(
            slug=profile.slug,
            uuid=str(profile.uuid),
            display_name=profile.display_name,
            professional_title=profile.professional_title,
            bio=profile.bio,
            photo_url=profile.photo_url,
            years_experience=profile.years_experience,
            current_position=profile.current_position,
            organization=profile.organization,
            specializations=profile.specializations,
            countries=profile.countries,
            universities=profile.universities,
            languages=profile.languages,
            is_featured=profile.is_featured,
            services=services or [],
        )


class InstructorProfileResponse(PublicInstructorProfileResponse):
    id: int
    user_id: int
    uuid: str | None = None
    is_published: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_entity(
        cls,
        profile: InstructorProfile,
    ) -> "InstructorProfileResponse":
        return cls(
            id=profile.id,
            user_id=profile.user_id,
            uuid=profile.uuid,
            slug=profile.slug,
            display_name=profile.display_name,
            professional_title=profile.professional_title,
            bio=profile.bio,
            photo_url=profile.photo_url,
            years_experience=profile.years_experience,
            current_position=profile.current_position,
            organization=profile.organization,
            specializations=profile.specializations,
            countries=profile.countries,
            universities=profile.universities,
            languages=profile.languages,
            is_featured=profile.is_featured,
            is_published=profile.is_published,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )


PublicProfileListResponse = PaginatedResponse[PublicInstructorProfileResponse]
InstructorProfileListResponse = PaginatedResponse[InstructorProfileResponse]
