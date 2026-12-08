from app.core.pagination import Page
from app.modules.announcement.cqrs.query import ListAnnouncementsQuery
from app.modules.announcement.cqrs.result import ListAnnouncementsResult
from app.modules.announcement.domain.entities import AnnouncementScope, AnnouncementStatus
from app.modules.announcement.domain.interfaces import IAnnouncementRepository


class ListAnnouncementsUseCase:
    def __init__(self, repo: IAnnouncementRepository) -> None:
        self.repo = repo

    async def execute(self, query: ListAnnouncementsQuery) -> ListAnnouncementsResult:
        scope = AnnouncementScope(query.scope) if query.scope else None
        status = AnnouncementStatus(query.status) if query.status else None

        items, total = await self.repo.list_all(
            scope=scope, status=status, course_id=query.course_id, pagination=query.pagination
        )

        return ListAnnouncementsResult(
            page=Page(items=items, total=total, offset=query.pagination.offset, limit=query.pagination.limit)
        )
