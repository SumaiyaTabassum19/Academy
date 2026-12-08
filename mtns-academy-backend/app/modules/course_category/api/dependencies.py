from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.course_category.domain.interfaces import ICourseCategoryRepository
from app.modules.course_category.infrastructure.persistence.repository import SQLAlchemyCourseCategoryRepository
from app.modules.course_category.use_cases.create_category import CreateCourseCategoryUseCase
from app.modules.course_category.use_cases.delete_category import DeleteCourseCategoryUseCase
from app.modules.course_category.use_cases.get_category import GetCourseCategoryUseCase
from app.modules.course_category.use_cases.list_categories import ListCourseCategoriesUseCase
from app.modules.course_category.use_cases.update_category import UpdateCourseCategoryUseCase


async def get_category_repo(db: AsyncSession = Depends(get_db)) -> ICourseCategoryRepository:
    return SQLAlchemyCourseCategoryRepository(db)


async def get_create_category_use_case(
    repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> CreateCourseCategoryUseCase:
    return CreateCourseCategoryUseCase(repo=repo)


async def get_update_category_use_case(
    repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> UpdateCourseCategoryUseCase:
    return UpdateCourseCategoryUseCase(repo=repo)


async def get_delete_category_use_case(
    repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> DeleteCourseCategoryUseCase:
    return DeleteCourseCategoryUseCase(repo=repo)


async def get_category_query_use_case(
    repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> GetCourseCategoryUseCase:
    return GetCourseCategoryUseCase(repo=repo)


async def get_list_categories_use_case(
    repo: ICourseCategoryRepository = Depends(get_category_repo),
) -> ListCourseCategoriesUseCase:
    return ListCourseCategoriesUseCase(repo=repo)
