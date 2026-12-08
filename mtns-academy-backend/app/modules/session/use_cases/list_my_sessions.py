from app.core.pagination import Page
from app.modules.session.cqrs.query import ListMySessionsQuery
from app.modules.session.cqrs.result import ListSessionsResult
from app.modules.session.domain.entities import UserSession
from app.modules.session.domain.interfaces import ISessionRepository


class ListMySessionsUseCase:
    def __init__(self, session_repo: ISessionRepository) -> None:
        self.session_repo = session_repo

    async def execute(self, query: ListMySessionsQuery) -> ListSessionsResult:
        sessions, total = await self.session_repo.list_for_user(
            user_id=query.user_id, include_revoked=query.include_revoked, pagination=query.pagination
        )
        page: Page[UserSession] = Page(
            items=sessions, total=total, offset=query.pagination.offset, limit=query.pagination.limit
        )
        return ListSessionsResult(page=page)
