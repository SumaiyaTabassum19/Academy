from app.core.pagination import Page
from app.modules.counseling.cqrs.query import ListOwnBookingsQuery
from app.modules.counseling.cqrs.result import ListBookingsResult
from app.modules.counseling.domain.entities import BookingStatus, CounselingBooking
from app.modules.counseling.domain.interfaces import ICounselingBookingRepository


class ListOwnBookingsUseCase:
    def __init__(self, booking_repo: ICounselingBookingRepository) -> None:
        self.booking_repo = booking_repo

    async def execute(self, query: ListOwnBookingsQuery) -> ListBookingsResult:
        status = BookingStatus(query.status) if query.status else None

        bookings, total = await self.booking_repo.list_all(
            student_id=query.student_id, status=status, pagination=query.pagination
        )

        page: Page[CounselingBooking] = Page(
            items=bookings, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListBookingsResult(page=page)
