from datetime import UTC, datetime, timedelta

import pytest

from app.modules.announcement.cqrs.command import CreateAnnouncementCommand
from app.modules.announcement.domain.entities import AnnouncementStatus
from app.modules.announcement.domain.events import AnnouncementCreatedEvent
from app.modules.announcement.domain.exceptions import AnnouncementInvalidScopeError
from app.modules.announcement.use_cases.create_announcement import CreateAnnouncementUseCase


@pytest.mark.asyncio
async def test_create_draft_when_no_publish_at(repo, event_bus) -> None:
    use_case = CreateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(CreateAnnouncementCommand(title="Hello", body="World", scope="global"))

    assert result.announcement.uuid is not None
    assert result.announcement.status == AnnouncementStatus.DRAFT
    assert result.announcement.published_at is None


@pytest.mark.asyncio
async def test_create_scheduled_when_future_publish_at(repo, event_bus) -> None:
    future = datetime.now(UTC) + timedelta(days=1)
    use_case = CreateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(
        CreateAnnouncementCommand(title="Hello", body="World", scope="global", publish_at=future)
    )

    assert result.announcement.status == AnnouncementStatus.SCHEDULED
    assert result.announcement.published_at == future


@pytest.mark.asyncio
async def test_create_publishes_announcement_created_event(repo, event_bus) -> None:
    received: list[AnnouncementCreatedEvent] = []

    async def handler(event: AnnouncementCreatedEvent) -> None:
        received.append(event)

    event_bus.subscribe(AnnouncementCreatedEvent, handler)

    use_case = CreateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    result = await use_case.execute(CreateAnnouncementCommand(title="Hello", body="World", scope="global"))

    assert len(received) == 1
    assert received[0].announcement_uuid == result.announcement.uuid
    assert received[0].scope == "global"


@pytest.mark.asyncio
async def test_create_raises_invalid_scope_when_course_only_without_course_id(repo, event_bus) -> None:
    use_case = CreateAnnouncementUseCase(repo=repo, event_bus=event_bus)
    with pytest.raises(AnnouncementInvalidScopeError):
        await use_case.execute(
            CreateAnnouncementCommand(title="Hello", body="World", scope="course_only", course_id=None)
        )
