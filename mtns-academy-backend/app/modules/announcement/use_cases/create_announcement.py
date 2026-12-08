from datetime import UTC, datetime

from app.core.event_bus import IEventBus
from app.modules.announcement.cqrs.command import CreateAnnouncementCommand
from app.modules.announcement.cqrs.result import AnnouncementResult
from app.modules.announcement.domain.entities import Announcement, AnnouncementScope
from app.modules.announcement.domain.events import AnnouncementCreatedEvent
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class CreateAnnouncementUseCase:
    def __init__(self, repo: IAnnouncementRepository, event_bus: IEventBus) -> None:
        self.repo = repo
        self.event_bus = event_bus

    async def execute(self, command: CreateAnnouncementCommand) -> AnnouncementResult:
        announcement = Announcement(
            title=command.title,
            body=command.body,
            scope=AnnouncementScope(command.scope),
            course_id=command.course_id,
            announcer_id=command.announcer_id,
        )

        announcement.validate_scope()

        if command.publish_at is not None and command.publish_at > datetime.now(UTC):
            announcement.schedule(command.publish_at)

        saved = await self.repo.create(announcement)

        await self.event_bus.publish(
            AnnouncementCreatedEvent(announcement_uuid=saved.uuid or "", title=saved.title, scope=saved.scope.value)
        )

        return AnnouncementResult(announcement=saved)
