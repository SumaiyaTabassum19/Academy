import pytest

from app.modules.announcement.cqrs.command import UpdateAnnouncementCommand
from app.modules.announcement.domain.entities import AnnouncementScope, AnnouncementStatus
from app.modules.announcement.domain.exceptions import AnnouncementAlreadyPublishedError
from app.modules.announcement.use_cases.update_announcement import UpdateAnnouncementUseCase


@pytest.mark.asyncio
async def test_update_title_and_body_on_draft(repo, event_bus, announcement_factory) -> None:
    announcement = announcement_factory(title="Original", body="Original body")
    saved = await repo.create(announcement)

    use_case = UpdateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(UpdateAnnouncementCommand(uuid=saved.uuid, title="Updated", body="Updated body"))

    assert result.announcement.title == "Updated"
    assert result.announcement.body == "Updated body"


@pytest.mark.asyncio
async def test_update_scope_on_draft(repo, event_bus, announcement_factory) -> None:
    announcement = announcement_factory(scope=AnnouncementScope.GLOBAL)
    saved = await repo.create(announcement)

    use_case = UpdateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(UpdateAnnouncementCommand(uuid=saved.uuid, scope="student_dashboard"))

    assert result.announcement.scope == AnnouncementScope.STUDENT_DASHBOARD


@pytest.mark.asyncio
async def test_update_raises_already_published_error(repo, event_bus, announcement_factory) -> None:
    announcement = announcement_factory()
    saved = await repo.create(announcement)
    saved.status = AnnouncementStatus.PUBLISHED
    await repo.update(saved)

    use_case = UpdateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    with pytest.raises(AnnouncementAlreadyPublishedError):
        await use_case.execute(UpdateAnnouncementCommand(uuid=saved.uuid, title="New title"))
