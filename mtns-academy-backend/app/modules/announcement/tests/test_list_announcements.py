import pytest

from app.core.pagination import PaginationParams
from app.modules.announcement.cqrs.query import ListAnnouncementsQuery
from app.modules.announcement.domain.entities import AnnouncementScope, AnnouncementStatus
from app.modules.announcement.use_cases.list_announcements import ListAnnouncementsUseCase


@pytest.mark.asyncio
async def test_list_returns_all_when_no_filters(repo, announcement_factory) -> None:
    await repo.create(announcement_factory(scope=AnnouncementScope.GLOBAL))
    await repo.create(announcement_factory(scope=AnnouncementScope.STUDENT_DASHBOARD))

    use_case = ListAnnouncementsUseCase(repo=repo)
    result = await use_case.execute(ListAnnouncementsQuery())

    assert result.page.total == 2
    assert len(result.page.items) == 2


@pytest.mark.asyncio
async def test_list_filters_by_scope(repo, announcement_factory) -> None:
    await repo.create(announcement_factory(scope=AnnouncementScope.GLOBAL))
    await repo.create(announcement_factory(scope=AnnouncementScope.STUDENT_DASHBOARD))

    use_case = ListAnnouncementsUseCase(repo=repo)
    result = await use_case.execute(ListAnnouncementsQuery(scope="global"))

    assert result.page.total == 1
    assert result.page.items[0].scope == AnnouncementScope.GLOBAL


@pytest.mark.asyncio
async def test_list_filters_by_status(repo, announcement_factory) -> None:
    draft = announcement_factory()
    await repo.create(draft)

    published = announcement_factory()
    saved_published = await repo.create(published)
    saved_published.status = AnnouncementStatus.PUBLISHED
    await repo.update(saved_published)

    use_case = ListAnnouncementsUseCase(repo=repo)
    result = await use_case.execute(ListAnnouncementsQuery(status="published"))

    assert result.page.total == 1
    assert result.page.items[0].uuid == saved_published.uuid


@pytest.mark.asyncio
async def test_list_paginates_correctly(repo, announcement_factory) -> None:
    for i in range(5):
        await repo.create(announcement_factory(title=f"Announcement {i}"))

    use_case = ListAnnouncementsUseCase(repo=repo)
    result = await use_case.execute(ListAnnouncementsQuery(pagination=PaginationParams(offset=0, limit=2)))

    assert result.page.total == 5
    assert len(result.page.items) == 2
    assert result.page.offset == 0
    assert result.page.limit == 2
