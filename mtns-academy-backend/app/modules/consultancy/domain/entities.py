from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class InstructorCandidate:
    uuid: str
    username: str
    first_name: str | None = None
    last_name: str | None = None

    @property
    def display_name(self) -> str:
        name = " ".join(
            part for part in (self.first_name, self.last_name) if part
        )
        return name or self.username or "Instructor"


@dataclass
class InstructorProfile:
    user_id: int
    slug: str
    professional_title: str

    id: int | None = None
    uuid: str | None = None

    bio: str | None = None
    photo_url: str | None = None
    years_experience: int = 0
    current_position: str | None = None
    organization: str | None = None

    specializations: list[str] = field(default_factory=list)
    countries: list[str] = field(default_factory=list)
    universities: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)

    is_featured: bool = False
    is_published: bool = False

    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None

    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None

    @property
    def display_name(self) -> str:
        name = " ".join(
            part for part in (self.first_name, self.last_name) if part
        )
        return name or self.username or "Instructor"
