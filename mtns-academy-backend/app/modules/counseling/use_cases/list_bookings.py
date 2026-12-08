from app.core.pagination import Page
from app.modules.counseling.cqrs.query import ListBookingsQuery
from app.modules.counseling.cqrs.result import ListBookingsResult
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository


class ListBookingsUseCase:
    def __init__(self, booking_repo: ICounselingBookingRepository) -> None:
        self.booking_repo = booking_repo

    async def execute(self, query: ListBookingsQuery) -> ListBookingsResult:
        status = BookingStatus(query.status) if query.status else None

        bookings, total = await self.booking_repo.list_all(
            slot_id=query.slot_id,
            student_id=query.student_id,
            instructor_id=query.instructor_id,
            status=status,
            pagination=query.pagination,
        )

        page: Page[CounselingBooking] = Page(
            items=bookings, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListBookingsResult(page=page)
