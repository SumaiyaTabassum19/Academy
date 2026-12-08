from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.blog.domain.interfaces import IBlogCategoryRepository, IBlogPostRepository, IPublicBlogPostRepository
from app.modules.blog.infrastructure.persistence.repository import (
    SQLAlchemyBlogCategoryRepository,
    SQLAlchemyBlogPostRepository,
    SQLAlchemyPublicBlogPostRepository,
)
from app.modules.blog.use_cases.categories import (
    CreateBlogCategoryUseCase,
    DeleteBlogCategoryUseCase,
    ListBlogCategoriesUseCase,
    UpdateBlogCategoryUseCase,
)
from app.modules.blog.use_cases.posts import (
    CreateBlogPostUseCase,
    DeleteBlogPostUseCase,
    GetBlogPostUseCase,
    ListBlogPostsUseCase,
    PublishBlogPostUseCase,
    UnpublishBlogPostUseCase,
    UpdateBlogPostUseCase,
)
from app.modules.blog.use_cases.public_posts import GetPublishedPostUseCase, ListPublishedPostsUseCase


async def get_category_repo(db: AsyncSession = Depends(get_db)) -> IBlogCategoryRepository:
    return SQLAlchemyBlogCategoryRepository(db)


async def get_post_repo(db: AsyncSession = Depends(get_db)) -> IBlogPostRepository:
    return SQLAlchemyBlogPostRepository(db)


async def get_public_post_repo(db: AsyncSession = Depends(get_db)) -> IPublicBlogPostRepository:
    return SQLAlchemyPublicBlogPostRepository(db)


async def get_create_category_use_case(
    repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> CreateBlogCategoryUseCase:
    return CreateBlogCategoryUseCase(repo)


async def get_update_category_use_case(
    repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> UpdateBlogCategoryUseCase:
    return UpdateBlogCategoryUseCase(repo)


async def get_delete_category_use_case(
    repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> DeleteBlogCategoryUseCase:
    return DeleteBlogCategoryUseCase(repo)


async def get_list_categories_use_case(
    repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> ListBlogCategoriesUseCase:
    return ListBlogCategoriesUseCase(repo)


async def get_create_post_use_case(
    post_repo: IBlogPostRepository = Depends(get_post_repo),
    category_repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> CreateBlogPostUseCase:
    return CreateBlogPostUseCase(post_repo, category_repo)


async def get_update_post_use_case(
    post_repo: IBlogPostRepository = Depends(get_post_repo),
    category_repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> UpdateBlogPostUseCase:
    return UpdateBlogPostUseCase(post_repo, category_repo)


async def get_publish_post_use_case(repo: IBlogPostRepository = Depends(get_post_repo)) -> PublishBlogPostUseCase:
    return PublishBlogPostUseCase(repo)


async def get_unpublish_post_use_case(repo: IBlogPostRepository = Depends(get_post_repo)) -> UnpublishBlogPostUseCase:
    return UnpublishBlogPostUseCase(repo)


async def get_delete_post_use_case(repo: IBlogPostRepository = Depends(get_post_repo)) -> DeleteBlogPostUseCase:
    return DeleteBlogPostUseCase(repo)


async def get_post_query_use_case(repo: IBlogPostRepository = Depends(get_post_repo)) -> GetBlogPostUseCase:
    return GetBlogPostUseCase(repo)


async def get_list_posts_use_case(
    post_repo: IBlogPostRepository = Depends(get_post_repo),
    category_repo: IBlogCategoryRepository = Depends(get_category_repo),
) -> ListBlogPostsUseCase:
    return ListBlogPostsUseCase(post_repo, category_repo)


async def get_published_post_use_case(
    repo: IPublicBlogPostRepository = Depends(get_public_post_repo),
    write_repo: IBlogPostRepository = Depends(get_post_repo),
) -> GetPublishedPostUseCase:
    return GetPublishedPostUseCase(repo, write_repo)


async def get_list_published_use_case(
    repo: IPublicBlogPostRepository = Depends(get_public_post_repo),
) -> ListPublishedPostsUseCase:
    return ListPublishedPostsUseCase(repo)
