from app.core.pagination import Page
from app.modules.counseling.cqrs.query import ListSlotsQuery
from app.modules.counseling.cqrs.result import ListSlotsResult
from app.modules.counseling.domain.entities import CounselingSlot, SlotStatus
from app.modules.counseling.domain.interfaces import ICounselingSlotRepository


class ListSlotsUseCase:
    def __init__(self, slot_repo: ICounselingSlotRepository) -> None:
        self.slot_repo = slot_repo

    async def execute(self, query: ListSlotsQuery) -> ListSlotsResult:
        status = SlotStatus(query.status) if query.status else None

        slots, total = await self.slot_repo.list_all(
            instructor_id=query.instructor_id,
            status=status,
            start_from=query.start_from,
            start_to=query.start_to,
            pagination=query.pagination,
        )

        page: Page[CounselingSlot] = Page(
            items=slots, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListSlotsResult(page=page)
