from app.modules.session.cqrs.query import GetSessionByUuidQuery
from app.modules.session.cqrs.result import GetSessionResult
from app.modules.session.domain.exceptions import SessionNotFoundError
from app.modules.session.domain.interfaces import ISessionRepository


class GetSessionUseCase:
    def __init__(self, session_repo: ISessionRepository) -> None:
        self.session_repo = session_repo

    async def execute(self, query: GetSessionByUuidQuery) -> GetSessionResult:
        found = await self.session_repo.get_by_uuid(query.uuid)
        if not found:
            raise SessionNotFoundError(f"Session with uuid '{query.uuid}' not found.")
        return GetSessionResult(session=found)
