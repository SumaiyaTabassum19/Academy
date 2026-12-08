from abc import ABC, abstractmethod

from app.core.pagination import PaginationParams
from app.modules.it_services.domain.entities import ITServiceRequest


class IITServiceRequestRepository(ABC):
    @abstractmethod
    async def create(self, request: ITServiceRequest) -> ITServiceRequest:
        pass

    @abstractmethod
    async def get_by_uuid(self, uuid: str) -> ITServiceRequest | None:
        pass

    @abstractmethod
    async def update(self, request: ITServiceRequest) -> ITServiceRequest:
        pass

    @abstractmethod
    async def list_requests(
        self,
        status: str | None = None,
        service_slug: str | None = None,
        search: str | None = None,
        pagination: PaginationParams = PaginationParams(),
    ) -> tuple[list[ITServiceRequest], int]:
        pass
