from app.modules.announcement.cqrs.command import DeleteAnnouncementCommand
from app.modules.announcement.domain.exceptions import AnnouncementNotFoundError
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class DeleteAnnouncementUseCase:
    def __init__(self, repo: IAnnouncementRepository) -> None:
        self.repo = repo

    async def execute(self, command: DeleteAnnouncementCommand) -> None:
        announcement = await self.repo.get_by_uuid(command.uuid)
        if announcement is None:
            raise AnnouncementNotFoundError(f"Announcement '{command.uuid}' not found.")

        await self.repo.delete(command.uuid)
