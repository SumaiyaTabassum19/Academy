from app.modules.announcement.cqrs.query import GetAnnouncementQuery
from app.modules.announcement.domain.entities import Announcement
from app.modules.announcement.domain.exceptions import AnnouncementNotFoundError
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class GetAnnouncementUseCase:
    def __init__(self, repo: IAnnouncementRepository) -> None:
        self.repo = repo

    async def execute(self, query: GetAnnouncementQuery) -> Announcement:
        announcement = await self.repo.get_by_uuid(query.uuid)
        if announcement is None:
            raise AnnouncementNotFoundError(f"Announcement '{query.uuid}' not found.")
        return announcement
