from app.core.event_bus import IEventBus
from app.modules.announcement.cqrs.command import PublishAnnouncementCommand
from app.modules.announcement.cqrs.result import AnnouncementResult
from app.modules.announcement.domain.events import AnnouncementPublishedEvent
from app.modules.announcement.domain.exceptions import AnnouncementNotFoundError
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class PublishAnnouncementUseCase:
    def __init__(self, repo: IAnnouncementRepository, event_bus: IEventBus) -> None:
        self.repo = repo
        self.event_bus = event_bus

    async def execute(self, command: PublishAnnouncementCommand) -> AnnouncementResult:
        announcement = await self.repo.get_by_uuid(command.uuid)
        if announcement is None:
            raise AnnouncementNotFoundError(f"Announcement '{command.uuid}' not found.")

        announcement.publish()

        saved = await self.repo.update(announcement)

        await self.event_bus.publish(AnnouncementPublishedEvent(announcement_uuid=saved.uuid or "", title=saved.title))

        return AnnouncementResult(announcement=saved)
