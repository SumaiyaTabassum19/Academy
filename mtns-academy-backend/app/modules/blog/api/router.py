from fastapi import APIRouter, Depends, Query

from app.core.auth import has_permission, require_permission
from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.blog.api.dependencies import (
    get_create_category_use_case,
    get_create_post_use_case,
    get_delete_category_use_case,
    get_delete_post_use_case,
    get_list_categories_use_case,
    get_list_posts_use_case,
    get_post_query_use_case,
    get_publish_post_use_case,
    get_unpublish_post_use_case,
    get_update_category_use_case,
    get_update_post_use_case,
)
from app.modules.blog.api.schemas import (
    BlogCategoryListResponse,
    BlogCategoryResponse,
    BlogPostListResponse,
    BlogPostResponse,
    CreateBlogCategoryRequest,
    CreateBlogPostRequest,
    PublishBlogPostRequest,
    UpdateBlogCategoryRequest,
    UpdateBlogPostRequest,
)
from app.modules.blog.cqrs.command import (
    CreateBlogCategoryCommand,
    CreateBlogPostCommand,
    DeleteBlogCategoryCommand,
    DeleteBlogPostCommand,
    PublishBlogPostCommand,
    UnpublishBlogPostCommand,
    UpdateBlogCategoryCommand,
    UpdateBlogPostCommand,
)
from app.modules.blog.cqrs.query import GetBlogPostByUuidQuery, ListBlogCategoriesQuery, ListBlogPostsQuery
from app.modules.blog.domain.entities import BlogPostStatus
from app.modules.blog.domain.exceptions import (
    BlogCategoryAlreadyExistsError,
    BlogCategoryCycleError,
    BlogCategoryHasChildrenError,
    BlogCategoryNotFoundError,
    BlogPostAlreadyPublishedError,
    BlogPostNotFoundError,
    BlogPostNotPublishedError,
    NotPostAuthorError,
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
from app.modules.user.domain.entities import User

router = APIRouter(prefix="/blog", tags=["blog"], route_class=CleanRoute)

DOMAIN_TO_APP = {
    BlogPostNotFoundError: ("BLOG_POST_NOT_FOUND", 404),
    BlogPostAlreadyPublishedError: ("BLOG_POST_ALREADY_PUBLISHED", 409),
    BlogPostNotPublishedError: ("BLOG_POST_NOT_PUBLISHED", 409),
    NotPostAuthorError: ("BLOG_NOT_POST_AUTHOR", 403),
    BlogCategoryNotFoundError: ("BLOG_CATEGORY_NOT_FOUND", 404),
    BlogCategoryAlreadyExistsError: ("BLOG_CATEGORY_ALREADY_EXISTS", 409),
    BlogCategoryHasChildrenError: ("BLOG_CATEGORY_HAS_CHILDREN", 409),
    BlogCategoryCycleError: ("BLOG_CATEGORY_CYCLE", 422),
}


def _map_error(exc: Exception) -> AppException:
    if type(exc) in DOMAIN_TO_APP:
        code, status = DOMAIN_TO_APP[type(exc)]
        return AppException(code=code, status_code=status, detail=str(exc))
    return AppException(code="UNKNOWN_ERROR", status_code=500, detail=str(exc))


# Whether an actor may act on someone else's post. Superusers always can;
# everyone else needs `blog:moderate`. Resolved as its own dependency so the
# permission is a data-driven role assignment rather than a hard-coded rule.
is_editor = has_permission("blog:moderate")


# ---------------------------------------------------------------- categories


@router.post(
    "/categories",
    dependencies=[Depends(require_permission("blog_category:create"))],
    response_model=SuccessEnvelope[BlogCategoryResponse],
    status_code=201,
    responses={409: {"model": ErrorEnvelope, "description": "Category already exists"}},
    summary="Create a blog category",
)
async def create_category(
    request: CreateBlogCategoryRequest, use_case: CreateBlogCategoryUseCase = Depends(get_create_category_use_case)
):
    try:
        result = await use_case.execute(
            CreateBlogCategoryCommand(
                name=request.name, description=request.description, parent_uuid=request.parent_uuid
            )
        )
    except (BlogCategoryAlreadyExistsError, BlogCategoryNotFoundError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=201, data=BlogCategoryResponse.from_entity(result.category))


@router.get(
    "/categories",
    dependencies=[Depends(require_permission("blog_category:list"))],
    response_model=SuccessEnvelope[BlogCategoryListResponse],
    summary="List blog categories",
)
async def list_categories(
    roots_only: bool = Query(default=False),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListBlogCategoriesUseCase = Depends(get_list_categories_use_case),
):
    result = await use_case.execute(
        ListBlogCategoriesQuery(roots_only=roots_only, pagination=PaginationParams(offset=offset, limit=limit))
    )
    return SuccessEnvelope(
        statusCode=200,
        data=BlogCategoryListResponse(
            items=[BlogCategoryResponse.from_entity(c) for c in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.patch(
    "/categories/{uuid}",
    dependencies=[Depends(require_permission("blog_category:update"))],
    response_model=SuccessEnvelope[BlogCategoryResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Category not found"},
        409: {"model": ErrorEnvelope, "description": "Name already taken"},
        422: {"model": ErrorEnvelope, "description": "That reparent would make a cycle"},
    },
    summary="Update a blog category",
)
async def update_category(
    uuid: str,
    request: UpdateBlogCategoryRequest,
    use_case: UpdateBlogCategoryUseCase = Depends(get_update_category_use_case),
):
    try:
        result = await use_case.execute(
            UpdateBlogCategoryCommand(
                uuid=uuid, name=request.name, description=request.description, parent_uuid=request.parent_uuid
            )
        )
    except (BlogCategoryNotFoundError, BlogCategoryAlreadyExistsError, BlogCategoryCycleError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogCategoryResponse.from_entity(result.category))


@router.delete(
    "/categories/{uuid}",
    dependencies=[Depends(require_permission("blog_category:delete"))],
    response_model=SuccessEnvelope[BlogCategoryResponse],
    responses={
        404: {"model": ErrorEnvelope, "description": "Category not found"},
        409: {"model": ErrorEnvelope, "description": "Category still has subcategories"},
    },
    summary="Delete a blog category",
)
async def delete_category(uuid: str, use_case: DeleteBlogCategoryUseCase = Depends(get_delete_category_use_case)):
    try:
        result = await use_case.execute(DeleteBlogCategoryCommand(uuid=uuid))
    except (BlogCategoryNotFoundError, BlogCategoryHasChildrenError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogCategoryResponse.from_entity(result.category))


# --------------------------------------------------------------------- posts


@router.post(
    "/posts",
    response_model=SuccessEnvelope[BlogPostResponse],
    status_code=201,
    responses={404: {"model": ErrorEnvelope, "description": "A category does not exist"}},
    summary="Create a blog post",
)
async def create_post(
    request: CreateBlogPostRequest,
    current_user: User = Depends(require_permission("blog:create")),
    use_case: CreateBlogPostUseCase = Depends(get_create_post_use_case),
):
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            CreateBlogPostCommand(
                title=request.title,
                content=request.content,
                author_id=current_user.id,
                excerpt=request.excerpt,
                cover_image_url=request.cover_image_url,
                category_uuids=request.category_uuids,
                meta_title=request.meta_title,
                meta_description=request.meta_description,
            )
        )
    except BlogCategoryNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=201, data=BlogPostResponse.from_entity(result.post))


@router.get("/posts", response_model=SuccessEnvelope[BlogPostListResponse], summary="List blog posts")
async def list_posts(
    status: BlogPostStatus | None = Query(default=None),
    category_uuid: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    mine_only: bool = Query(default=False, description="Only posts you wrote."),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    current_user: User = Depends(require_permission("blog:list")),
    editor: bool = Depends(is_editor),
    use_case: ListBlogPostsUseCase = Depends(get_list_posts_use_case),
):
    """Includes drafts. A contributor sees only their own; an editor sees all."""
    author_id = None if editor and not mine_only else current_user.id
    try:
        result = await use_case.execute(
            ListBlogPostsQuery(
                status=status,
                category_uuid=category_uuid,
                search=search,
                pagination=PaginationParams(offset=offset, limit=limit),
            ),
            author_id=author_id,
        )
    except BlogCategoryNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(
        statusCode=200,
        data=BlogPostListResponse(
            items=[BlogPostResponse.from_entity(p) for p in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/posts/{uuid}",
    dependencies=[Depends(require_permission("blog:read"))],
    response_model=SuccessEnvelope[BlogPostResponse],
    responses={404: {"model": ErrorEnvelope, "description": "Post not found"}},
    summary="Get a blog post by UUID",
)
async def get_post(uuid: str, use_case: GetBlogPostUseCase = Depends(get_post_query_use_case)):
    try:
        post = await use_case.by_uuid(GetBlogPostByUuidQuery(uuid=uuid))
    except BlogPostNotFoundError as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogPostResponse.from_entity(post))


@router.patch(
    "/posts/{uuid}",
    response_model=SuccessEnvelope[BlogPostResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not your post"},
        404: {"model": ErrorEnvelope, "description": "Post not found"},
    },
    summary="Update a blog post",
)
async def update_post(
    uuid: str,
    request: UpdateBlogPostRequest,
    current_user: User = Depends(require_permission("blog:update")),
    editor: bool = Depends(is_editor),
    use_case: UpdateBlogPostUseCase = Depends(get_update_post_use_case),
):
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            UpdateBlogPostCommand(
                uuid=uuid,
                actor_id=current_user.id,
                actor_is_editor=editor,
                title=request.title,
                content=request.content,
                excerpt=request.excerpt,
                cover_image_url=request.cover_image_url,
                category_uuids=request.category_uuids,
                meta_title=request.meta_title,
                meta_description=request.meta_description,
            )
        )
    except (BlogPostNotFoundError, NotPostAuthorError, BlogCategoryNotFoundError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogPostResponse.from_entity(result.post))


@router.post(
    "/posts/{uuid}/publish",
    response_model=SuccessEnvelope[BlogPostResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not your post"},
        404: {"model": ErrorEnvelope, "description": "Post not found"},
        409: {"model": ErrorEnvelope, "description": "Already published"},
    },
    summary="Publish or schedule a blog post",
)
async def publish_post(
    uuid: str,
    request: PublishBlogPostRequest,
    current_user: User = Depends(require_permission("blog:publish")),
    editor: bool = Depends(is_editor),
    use_case: PublishBlogPostUseCase = Depends(get_publish_post_use_case),
):
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            PublishBlogPostCommand(
                uuid=uuid, actor_id=current_user.id, actor_is_editor=editor, scheduled_for=request.scheduled_for
            )
        )
    except (BlogPostNotFoundError, NotPostAuthorError, BlogPostAlreadyPublishedError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogPostResponse.from_entity(result.post))


@router.post(
    "/posts/{uuid}/unpublish",
    response_model=SuccessEnvelope[BlogPostResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not your post"},
        404: {"model": ErrorEnvelope, "description": "Post not found"},
        409: {"model": ErrorEnvelope, "description": "Not published"},
    },
    summary="Return a published post to draft",
)
async def unpublish_post(
    uuid: str,
    current_user: User = Depends(require_permission("blog:publish")),
    editor: bool = Depends(is_editor),
    use_case: UnpublishBlogPostUseCase = Depends(get_unpublish_post_use_case),
):
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            UnpublishBlogPostCommand(uuid=uuid, actor_id=current_user.id, actor_is_editor=editor)
        )
    except (BlogPostNotFoundError, NotPostAuthorError, BlogPostNotPublishedError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogPostResponse.from_entity(result.post))


@router.delete(
    "/posts/{uuid}",
    response_model=SuccessEnvelope[BlogPostResponse],
    responses={
        403: {"model": ErrorEnvelope, "description": "Not your post"},
        404: {"model": ErrorEnvelope, "description": "Post not found"},
    },
    summary="Delete a blog post",
)
async def delete_post(
    uuid: str,
    current_user: User = Depends(require_permission("blog:delete")),
    editor: bool = Depends(is_editor),
    use_case: DeleteBlogPostUseCase = Depends(get_delete_post_use_case),
):
    """Soft delete. The row stays so an inbound link resolves to a 404 rather
    than a slug someone else can immediately claim."""
    assert current_user.id is not None
    try:
        result = await use_case.execute(
            DeleteBlogPostCommand(uuid=uuid, actor_id=current_user.id, actor_is_editor=editor)
        )
    except (BlogPostNotFoundError, NotPostAuthorError) as e:
        raise _map_error(e) from e
    return SuccessEnvelope(statusCode=200, data=BlogPostResponse.from_entity(result.post))
