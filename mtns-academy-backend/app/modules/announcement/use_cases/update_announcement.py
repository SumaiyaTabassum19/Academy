from app.core.event_bus import IEventBus
from app.modules.announcement.cqrs.command import UpdateAnnouncementCommand
from app.modules.announcement.cqrs.result import AnnouncementResult
from app.modules.announcement.domain.entities import AnnouncementScope, AnnouncementStatus
from app.modules.announcement.domain.events import AnnouncementUpdatedEvent
from app.modules.announcement.domain.exceptions import AnnouncementAlreadyPublishedError, AnnouncementNotFoundError
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class UpdateAnnouncementUseCase:
    def __init__(self, repo: IAnnouncementRepository, event_bus: IEventBus) -> None:
        self.repo = repo
        self.event_bus = event_bus

    async def execute(self, command: UpdateAnnouncementCommand) -> AnnouncementResult:
        announcement = await self.repo.get_by_uuid(command.uuid)
        if announcement is None:
            raise AnnouncementNotFoundError(f"Announcement '{command.uuid}' not found.")

        if announcement.status == AnnouncementStatus.PUBLISHED:
            raise AnnouncementAlreadyPublishedError("Cannot update an already-published announcement.")

        if command.title is not None:
            announcement.title = command.title
        if command.body is not None:
            announcement.body = command.body
        if command.scope is not None:
            announcement.scope = AnnouncementScope(command.scope)
        if command.course_id is not None:
            announcement.course_id = command.course_id
        if command.publish_at is not None:
            announcement.published_at = command.publish_at

        announcement.validate_scope()

        saved = await self.repo.update(announcement)

        await self.event_bus.publish(AnnouncementUpdatedEvent(announcement_uuid=saved.uuid or "", title=saved.title))

        return AnnouncementResult(announcement=saved)
