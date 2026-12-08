from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.core.cache import NullCache, RedisCache, create_redis_client
from app.core.event_bus import InMemoryEventBus
from app.core.exception_handlers import (
    app_exception_handler,
    auth_exception_handler,
    http_exception_handler,
    rbac_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.exceptions import AppException
from app.core.health import check_database, check_redis
from app.core.response import SuccessEnvelope
from app.core.seed import seed_superuser
from app.core.settings import settings
from app.modules.announcement.api.router import router as announcement_router
from app.modules.auth.api.router import router as auth_router
from app.modules.auth.domain.exception import AuthenticationError
from app.modules.auth.infrastructure.event_handlers import (
    create_invalidate_user_caches_handler,
)
from app.modules.blog.api.public_router import router as blog_public_router
from app.modules.career.api.public_router import router as career_public_router
from app.modules.career.api.router import router as career_router
from app.modules.career.api.application_router import router as career_application_router
from app.modules.scholarship.api.public_router import (
    router as scholarship_public_router,
)
from app.modules.scholarship.api.router import router as scholarship_router
from app.modules.scholarship.api.application_router import (
    router as scholarship_application_router,
)
from app.modules.blog.api.router import router as blog_router
from app.modules.counseling.api.router import router as counseling_router
from app.modules.consultancy.api.router import router as consultancy_router
from app.modules.consultancy.api.public_router import (
    router as consultancy_public_router,
)
from app.modules.counseling.domain.events import (
    CounselingBookingApprovedEvent,
    CounselingBookingRejectedEvent,
    CounselingBookingRequestedEvent,
)
from app.modules.course.api.public_router import (
    category_router as course_public_category_router,
)
from app.modules.course.api.public_router import router as course_public_router
from app.modules.course.api.review_router import router as course_review_router
from app.modules.course.api.question_router import router as course_question_router
from app.modules.course.api.router import router as course_router
from app.modules.course_category.api.router import router as course_category_router
from app.modules.course_enrollment.api.router import router as course_enrollment_router
from app.modules.notification.api.router import router as notification_router
from app.modules.email.api.router import router as email_router
from app.modules.notification.infrastructure.event_handlers import (
    create_booking_approved_handler,
    create_booking_rejected_handler,
    create_booking_requested_handler,
    create_payment_failed_handler,
    create_payment_succeeded_handler,
    create_refund_processed_handler,
)
from app.modules.otp.api.router import router as otp_router
from app.modules.payment.api.public_router import router as payment_public_router
from app.modules.guest_course_order.api.router import router as guest_course_order_router
from app.modules.payment.api.router import router as payment_router
from app.modules.payment.domain.events import (
    PaymentFailedEvent,
    PaymentSucceededEvent,
    RefundProcessedEvent,
)
from app.modules.rbac.api.router import router as rbac_router
from app.modules.rbac.domain.exception import RbacError
from app.modules.session.api.router import router as session_router
from app.modules.user.api.router import router as user_router
from app.modules.user.domain.events import UserUpdatedEvent
from app.modules.it_services.api.router import router as it_services_router
from app.modules.rd_services.api.router import router as rd_services_router
from app.modules.it_services.api.catalog_router import it_service_catalog_router, rd_service_catalog_router
from app.modules.site_stats.api.public_router import router as site_stats_public_router
from app.modules.contact.api.public_router import router as contact_public_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    app.state.event_bus = InMemoryEventBus()
    try:
        redis = await create_redis_client()
        await redis.ping()  # type: ignore[misc]
        app.state.cache_service = RedisCache(redis)
    except Exception:
        app.state.cache_service = NullCache()

    # Wire cross-module cache invalidation via domain events.
    # Auth module subscribes to user updates so it can clear its own caches
    # instead of having the user module delete auth cache keys directly.
    invalidate_handler = create_invalidate_user_caches_handler(app.state.cache_service)
    app.state.event_bus.subscribe(UserUpdatedEvent, invalidate_handler)

    # Notifications hang off events rather than being called inline, because
    # losing a receipt is recoverable where losing a payment is not.
    app.state.event_bus.subscribe(
        PaymentSucceededEvent, create_payment_succeeded_handler()
    )
    app.state.event_bus.subscribe(PaymentFailedEvent, create_payment_failed_handler())
    app.state.event_bus.subscribe(
        RefundProcessedEvent, create_refund_processed_handler()
    )
    app.state.event_bus.subscribe(
        CounselingBookingRequestedEvent, create_booking_requested_handler()
    )
    app.state.event_bus.subscribe(
        CounselingBookingApprovedEvent, create_booking_approved_handler()
    )
    app.state.event_bus.subscribe(
        CounselingBookingRejectedEvent, create_booking_rejected_handler()
    )

    await seed_superuser()

    yield
    app.state.event_bus = None
    if isinstance(app.state.cache_service, RedisCache):
        await app.state.cache_service._client.close()


app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan, docs_url=None)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_docs():
    html = get_swagger_ui_html(
        openapi_url=app.openapi_url or "/openapi.json",
        title=f"{app.title} - API Documentation",
    ).body.decode("utf-8")

    html = html.replace(
        "</head>",
        '<link rel="stylesheet" href="/docs-theme.css"></head>',
    )

    controls = """
    <button id="mtns-theme-toggle" type="button"
      style="position:fixed;right:22px;top:18px;z-index:9999;padding:10px 15px;border:1px solid #94a3b8;border-radius:8px;background:#fff;color:#111827;cursor:pointer;font-weight:600">
      Dark mode
    </button>
    <script>
    (function () {
      const key = 'mtns-docs-theme';
      const button = document.getElementById('mtns-theme-toggle');
      function apply(theme) {
        const dark = theme === 'dark';
        document.body.classList.toggle('mtns-dark', dark);
        button.textContent = dark ? '☀️ Light mode' : '🌙 Dark mode';
        button.setAttribute('aria-pressed', String(dark));
      }
      let saved = localStorage.getItem(key);
      if (!saved) saved = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      apply(saved);
      button.addEventListener('click', function () {
        const next = document.body.classList.contains('mtns-dark') ? 'light' : 'dark';
        localStorage.setItem(key, next);
        apply(next);
      });
    })();
    </script>
    """
    html = html.replace("</body>", controls + "</body>")
    return HTMLResponse(html)


@app.get("/docs-theme.css", include_in_schema=False)
async def swagger_theme_css():
    css = """
    body.mtns-dark { background:#0b1220 !important; color:#e5e7eb !important; }
    body.mtns-dark .swagger-ui { color:#e5e7eb; }
    body.mtns-dark .swagger-ui .info .title,
    body.mtns-dark .swagger-ui .opblock-tag,
    body.mtns-dark .swagger-ui .opblock-tag small,
    body.mtns-dark .swagger-ui .parameter__name,
    body.mtns-dark .swagger-ui .parameter__type,
    body.mtns-dark .swagger-ui label,
    body.mtns-dark .swagger-ui section.models h4,
    body.mtns-dark .swagger-ui .response-col_status,
    body.mtns-dark .swagger-ui table thead tr td,
    body.mtns-dark .swagger-ui table thead tr th { color:#e5e7eb !important; }
    body.mtns-dark .swagger-ui .scheme-container,
    body.mtns-dark .swagger-ui section.models,
    body.mtns-dark .swagger-ui .model-box,
    body.mtns-dark .swagger-ui .model,
    body.mtns-dark .swagger-ui .opblock,
    body.mtns-dark .swagger-ui .responses-wrapper,
    body.mtns-dark .swagger-ui .opblock-body { background:#111827 !important; }
    body.mtns-dark .swagger-ui .opblock,
    body.mtns-dark .swagger-ui section.models,
    body.mtns-dark .swagger-ui .model-box { border-color:#374151 !important; }
    body.mtns-dark .swagger-ui input,
    body.mtns-dark .swagger-ui select,
    body.mtns-dark .swagger-ui textarea { background:#1f2937 !important; color:#f9fafb !important; border-color:#4b5563 !important; }
    body.mtns-dark .swagger-ui .response-col_description,
    body.mtns-dark .swagger-ui .markdown p,
    body.mtns-dark .swagger-ui .renderedMarkdown p { color:#d1d5db; }
    """
    return Response(content=css, media_type="text/css")


UPLOAD_ROOT = Path("/app/uploads")
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_ROOT), name="uploads")

app.add_exception_handler(AuthenticationError, auth_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(HTTPException, http_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, unhandled_exception_handler)
app.add_exception_handler(RbacError, rbac_exception_handler)  # type: ignore[arg-type]

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS_LIST,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get(
    "/health",
    response_model=SuccessEnvelope[dict[str, str]],
    response_model_exclude_none=True,
    summary="Health check",
)
async def health() -> SuccessEnvelope[dict[str, str]]:
    db_ok = await check_database()
    redis_ok = await check_redis()
    return SuccessEnvelope(
        statusCode=200,
        data={
            "database": "ok" if db_ok else "unreachable",
            "redis": "ok" if redis_ok else "unreachable",
        },
    )


app.include_router(user_router, prefix=settings.API_V1_PREFIX)
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(otp_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_category_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_enrollment_router, prefix=settings.API_V1_PREFIX)
app.include_router(announcement_router, prefix=settings.API_V1_PREFIX)
app.include_router(rbac_router, prefix=settings.API_V1_PREFIX)
app.include_router(counseling_router, prefix=settings.API_V1_PREFIX)
app.include_router(consultancy_router, prefix=settings.API_V1_PREFIX)
app.include_router(consultancy_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(session_router, prefix=settings.API_V1_PREFIX)
app.include_router(payment_router, prefix=settings.API_V1_PREFIX)
app.include_router(payment_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(guest_course_order_router, prefix=settings.API_V1_PREFIX)
app.include_router(notification_router, prefix=settings.API_V1_PREFIX)
app.include_router(email_router, prefix=settings.API_V1_PREFIX)
app.include_router(blog_router, prefix=settings.API_V1_PREFIX)
app.include_router(blog_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(career_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(career_router, prefix=settings.API_V1_PREFIX)
app.include_router(career_application_router, prefix=settings.API_V1_PREFIX)
app.include_router(scholarship_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(scholarship_router, prefix=settings.API_V1_PREFIX)
app.include_router(scholarship_application_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_review_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_question_router, prefix=settings.API_V1_PREFIX)
app.include_router(course_public_category_router, prefix=settings.API_V1_PREFIX)


app.include_router(it_services_router, prefix=settings.API_V1_PREFIX)
app.include_router(rd_services_router, prefix=settings.API_V1_PREFIX)
app.include_router(it_service_catalog_router, prefix=settings.API_V1_PREFIX)
app.include_router(rd_service_catalog_router, prefix=settings.API_V1_PREFIX)
app.include_router(site_stats_public_router, prefix=settings.API_V1_PREFIX)
app.include_router(contact_public_router, prefix=settings.API_V1_PREFIX)
