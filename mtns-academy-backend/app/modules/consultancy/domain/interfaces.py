from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.consultancy.domain.entities import (
    InstructorCandidate,
    InstructorProfile,
)


class IInstructorProfileRepository(ABC):

    @abstractmethod
    async def get_by_id(self, profile_id: int) -> InstructorProfile | None:
        pass

    @abstractmethod
    async def get_by_user_id(self, user_id: int) -> InstructorProfile | None:
        pass

    async def is_active_instructor_user(self, user_id: int) -> bool:
        raise NotImplementedError

    async def get_active_instructor_user_id_by_uuid(
        self, user_uuid: str
    ) -> int | None:
        raise NotImplementedError

    async def list_active_instructors(
        self,
    ) -> list[InstructorCandidate]:
        raise NotImplementedError

    async def profile_identity_in_use(self, user_id: int, slug: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def get_by_slug(
        self,
        slug: str,
        published_only: bool = True,
    ) -> InstructorProfile | None:
        pass

    @abstractmethod
    async def create(
        self,
        profile: InstructorProfile,
    ) -> InstructorProfile:
        pass

    @abstractmethod
    async def update(
        self,
        profile: InstructorProfile,
    ) -> InstructorProfile:
        pass

    @abstractmethod
    async def list_public(
        self,
        search: str | None = None,
        country: str | None = None,
        university: str | None = None,
        specialization: str | None = None,
        sort_by: str = "featured",
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[InstructorProfile], int]:
        pass

    @abstractmethod
    async def list_all(
        self,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[InstructorProfile], int]:
        pass

    @abstractmethod
    async def soft_delete(self, profile_id: int) -> bool:
        pass
