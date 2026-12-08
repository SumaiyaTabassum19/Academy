"""The anonymous blog surface.

Every route here is reachable with no credential, so nothing may be optional
about the filtering: these handlers go through `IPublicBlogPostRepository`,
which has no way to express "include drafts", and serialise through
`PublicBlogPostResponse`, which has no author or status field. A field added to
the admin schema later cannot leak out here by default.

Responses carry a `Cache-Control` for the CDN in front of the public site. A
published post changes rarely; a stale-while-revalidate window means a burst of
traffic to a newly shared article does not become a burst of database reads.
"""

from fastapi import APIRouter, Depends, Query, Response

from app.core.exceptions import AppException
from app.core.pagination import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, PaginationParams
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, ErrorEnvelope, SuccessEnvelope
from app.modules.blog.api.dependencies import (
    get_list_categories_use_case,
    get_list_published_use_case,
    get_published_post_use_case,
)
from app.modules.blog.api.schemas import (
    BlogCategoryListResponse,
    BlogCategoryResponse,
    PublicBlogPostListResponse,
    PublicBlogPostResponse,
    PublicBlogPostSummary,
)
from app.modules.blog.cqrs.query import GetPublishedPostBySlugQuery, ListBlogCategoriesQuery, ListPublishedPostsQuery
from app.modules.blog.domain.exceptions import BlogPostNotFoundError
from app.modules.blog.use_cases.categories import ListBlogCategoriesUseCase
from app.modules.blog.use_cases.public_posts import GetPublishedPostUseCase, ListPublishedPostsUseCase

router = APIRouter(prefix="/public/blog", tags=["blog-public"], route_class=CleanRoute)

FEED_CACHE = "public, s-maxage=300, stale-while-revalidate=600"
POST_CACHE = "public, s-maxage=600, stale-while-revalidate=1800"


@router.get(
    "/posts",
    dependencies=[Depends(rate_limit(limit=120, window_seconds=60, scope="public:blog:list"))],
    response_model=SuccessEnvelope[PublicBlogPostListResponse],
    summary="List published blog posts",
)
async def list_posts(
    response: Response,
    category: str | None = Query(default=None, description="Category slug."),
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListPublishedPostsUseCase = Depends(get_list_published_use_case),
):
    result = await use_case.execute(
        ListPublishedPostsQuery(
            category_slug=category, search=search, pagination=PaginationParams(offset=offset, limit=limit)
        )
    )
    response.headers["Cache-Control"] = FEED_CACHE
    return SuccessEnvelope(
        statusCode=200,
        data=PublicBlogPostListResponse(
            items=[PublicBlogPostSummary.from_entity(p) for p in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/categories",
    dependencies=[Depends(rate_limit(limit=120, window_seconds=60, scope="public:blog:categories"))],
    response_model=SuccessEnvelope[BlogCategoryListResponse],
    summary="List blog categories",
)
async def list_categories(
    response: Response,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    use_case: ListBlogCategoriesUseCase = Depends(get_list_categories_use_case),
):
    result = await use_case.execute(ListBlogCategoriesQuery(pagination=PaginationParams(offset=offset, limit=limit)))
    response.headers["Cache-Control"] = FEED_CACHE
    return SuccessEnvelope(
        statusCode=200,
        data=BlogCategoryListResponse(
            items=[BlogCategoryResponse.from_entity(c) for c in result.page.items],
            total=result.page.total,
            offset=result.page.offset,
            limit=result.page.limit,
        ),
    )


@router.get(
    "/posts/{slug}",
    dependencies=[Depends(rate_limit(limit=240, window_seconds=60, scope="public:blog:read"))],
    response_model=SuccessEnvelope[PublicBlogPostResponse],
    responses={404: {"model": ErrorEnvelope, "description": "No published post with that slug"}},
    summary="Read a published blog post",
)
async def get_post(
    slug: str, response: Response, use_case: GetPublishedPostUseCase = Depends(get_published_post_use_case)
):
    """A draft, a scheduled post whose time has not come, and a deleted post all
    return the same 404 — the response must not reveal that the slug exists."""
    try:
        post = await use_case.execute(GetPublishedPostBySlugQuery(slug=slug))
    except BlogPostNotFoundError as e:
        raise AppException(code="BLOG_POST_NOT_FOUND", status_code=404, detail=str(e)) from e
    response.headers["Cache-Control"] = POST_CACHE
    return SuccessEnvelope(statusCode=200, data=PublicBlogPostResponse.from_entity(post))
