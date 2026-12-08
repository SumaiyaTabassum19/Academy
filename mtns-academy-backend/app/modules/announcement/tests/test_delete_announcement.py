import pytest

from app.modules.announcement.cqrs.command import DeleteAnnouncementCommand
from app.modules.announcement.domain.exceptions import AnnouncementNotFoundError
from app.modules.announcement.use_cases.delete_announcement import DeleteAnnouncementUseCase


@pytest.mark.asyncio
async def test_delete_existing_announcement(repo, announcement_factory) -> None:
    announcement = announcement_factory()
    saved = await repo.create(announcement)

    use_case = DeleteAnnouncementUseCase(repo=repo)
    await use_case.execute(DeleteAnnouncementCommand(uuid=saved.uuid))

    assert await repo.get_by_uuid(saved.uuid) is None


@pytest.mark.asyncio
async def test_delete_raises_not_found_for_unknown_uuid(repo) -> None:
    use_case = DeleteAnnouncementUseCase(repo=repo)
    with pytest.raises(AnnouncementNotFoundError):
        await use_case.execute(DeleteAnnouncementCommand(uuid="00000000-0000-0000-0000-000000000000"))
