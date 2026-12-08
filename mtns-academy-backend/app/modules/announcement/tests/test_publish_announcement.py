import pytest

from app.modules.announcement.cqrs.command import PublishAnnouncementCommand
from app.modules.announcement.domain.entities import AnnouncementStatus
from app.modules.announcement.domain.events import AnnouncementPublishedEvent
from app.modules.announcement.domain.exceptions import AnnouncementAlreadyPublishedError, AnnouncementNotFoundError
from app.modules.announcement.use_cases.publish_announcement import PublishAnnouncementUseCase


@pytest.mark.asyncio
async def test_publish_draft_sets_published_status(repo, event_bus, announcement_factory) -> None:
    announcement = announcement_factory()
    saved = await repo.create(announcement)

    use_case = PublishAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(PublishAnnouncementCommand(uuid=saved.uuid))

    assert result.announcement.status == AnnouncementStatus.PUBLISHED
    assert result.announcement.published_at is not None


@pytest.mark.asyncio
async def test_publish_fires_announcement_published_event(repo, event_bus, announcement_factory) -> None:
    received: list[AnnouncementPublishedEvent] = []

    async def handler(event: AnnouncementPublishedEvent) -> None:
        received.append(event)

    event_bus.subscribe(AnnouncementPublishedEvent, handler)

    announcement = announcement_factory()
    saved = await repo.create(announcement)

    use_case = PublishAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(PublishAnnouncementCommand(uuid=saved.uuid))

    assert len(received) == 1
    assert received[0].announcement_uuid == result.announcement.uuid


@pytest.mark.asyncio
async def test_publish_raises_already_published_error(repo, event_bus, announcement_factory) -> None:
    announcement = announcement_factory()
    saved = await repo.create(announcement)
    saved.status = AnnouncementStatus.PUBLISHED
    await repo.update(saved)

    use_case = PublishAnnouncementUseCase(repo=repo, event_bus=event_bus)
    with pytest.raises(AnnouncementAlreadyPublishedError):
        await use_case.execute(PublishAnnouncementCommand(uuid=saved.uuid))


@pytest.mark.asyncio
async def test_publish_raises_not_found_for_unknown_uuid(repo, event_bus) -> None:
    use_case = PublishAnnouncementUseCase(repo=repo, event_bus=event_bus)
    with pytest.raises(AnnouncementNotFoundError):
        await use_case.execute(PublishAnnouncementCommand(uuid="00000000-0000-0000-0000-000000000000"))
