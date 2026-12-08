from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.consultancy.domain.interfaces import IInstructorProfileRepository
from app.modules.consultancy.infrastructure.persistence.repository import (
    SQLAlchemyInstructorProfileRepository,
)
from app.modules.consultancy.use_cases.profile_use_cases import (
    CreateInstructorProfileUseCase,
    CreateMyInstructorProfileUseCase,
    DeleteInstructorProfileUseCase,
    GetMyInstructorProfileUseCase,
    GetPublicInstructorProfileUseCase,
    ListActiveInstructorCandidatesUseCase,
    ListInstructorProfilesUseCase,
    ListPublicInstructorProfilesUseCase,
    UpdateInstructorProfileUseCase,
    UpdateMyInstructorProfileUseCase,
)


async def get_instructor_profile_repo(
    db: AsyncSession = Depends(get_db),
) -> IInstructorProfileRepository:
    return SQLAlchemyInstructorProfileRepository(db)


async def get_list_public_profiles_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> ListPublicInstructorProfilesUseCase:
    return ListPublicInstructorProfilesUseCase(repository)


async def get_public_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> GetPublicInstructorProfileUseCase:
    return GetPublicInstructorProfileUseCase(repository)


async def get_my_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> GetMyInstructorProfileUseCase:
    return GetMyInstructorProfileUseCase(repository)


async def get_list_active_instructor_candidates_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> ListActiveInstructorCandidatesUseCase:
    return ListActiveInstructorCandidatesUseCase(repository)


async def get_create_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> CreateInstructorProfileUseCase:
    return CreateInstructorProfileUseCase(repository)


async def get_create_my_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> CreateMyInstructorProfileUseCase:
    return CreateMyInstructorProfileUseCase(repository)


async def get_update_my_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> UpdateMyInstructorProfileUseCase:
    return UpdateMyInstructorProfileUseCase(repository)


async def get_list_profiles_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> ListInstructorProfilesUseCase:
    return ListInstructorProfilesUseCase(repository)


async def get_update_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> UpdateInstructorProfileUseCase:
    return UpdateInstructorProfileUseCase(repository)


async def get_delete_profile_use_case(
    repository: IInstructorProfileRepository = Depends(get_instructor_profile_repo),
) -> DeleteInstructorProfileUseCase:
    return DeleteInstructorProfileUseCase(repository)
