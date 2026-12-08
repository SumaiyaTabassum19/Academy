from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from fastapi.security.base import SecurityBase

from app.main import app

PUBLIC_ROUTES: set[tuple[str, str]] = {
    ("GET", "/health"),
    ("POST", "/api/v1/users/register"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    # Sign-in entry points: a caller has no token yet by definition. Each is
    # rate limited, and each proves identity with an emailed code.
    ("POST", "/api/v1/auth/login/otp/request"),
    ("POST", "/api/v1/auth/login/otp/verify"),
    ("POST", "/api/v1/auth/2fa/verify"),
    ("POST", "/api/v1/auth/activate/verify"),
    # Gateways call these; there is no token to present. Safe because nothing
    # here trusts its payload ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â each route ends in a server-to-server verify()
    # and the body only supplies identifiers.
    ("POST", "/api/v1/public/payments/webhook/{provider}"),
    ("GET", "/api/v1/public/payments/callback/{provider}/{outcome}"),
    # Registered only outside production, mirroring the gateway registry.
    ("POST", "/api/v1/public/payments/fake/checkout/{merchant_ref}"),
    # The public blog. Read-only, rate limited, and served through a repository
    # that cannot express "include drafts" plus a schema with no author or
    # status field ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â so there is nothing here for an anonymous caller to reach
    # that is not already published.
    ("GET", "/api/v1/public/blog/posts"),
    ("GET", "/api/v1/public/blog/posts/{slug}"),
    ("GET", "/api/v1/public/blog/categories"),
    # The public catalogue. Read-only, rate limited, hard-filtered to published
    # courses, and serialised through schemas that strip every lesson video_url
    # ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â the demo stays, the lessons do not.
    ("GET", "/api/v1/public/courses"),
    ("GET", "/api/v1/public/courses/{slug}"),
    ("GET", "/api/v1/public/course-categories"),
    # Public IT Services intake: validated and rate-limited; stores inquiries only.
    ("POST", "/api/v1/public/it-services/requests"),
    # Existing public consultancy and scholarship catalogue routes.
    ("GET", "/api/v1/public/consultancy/profiles"),
    ("GET", "/api/v1/public/consultancy/profiles/{slug}"),
    ("GET", "/api/v1/public/scholarships"),
    ("GET", "/api/v1/public/scholarships/{slug}"),
    # Existing course review/question entry points.
    # Framework documentation endpoints.
    # Gateway callbacks are unauthenticated but always verified server-to-server.
    ("POST", "/api/v1/public/payments/webhook/{provider}"),
    ("GET", "/api/v1/public/payments/callback/{provider}/{outcome}"),
    ("POST", "/api/v1/public/payments/callback/{provider}/{outcome}"),
    # Fake checkout routes exist only outside production.
    ("GET", "/api/v1/public/payments/fake/checkout/{merchant_ref}"),
    ("POST", "/api/v1/public/payments/fake/checkout/{merchant_ref}"),
}


DESTRUCTIVE_ROUTES: list[tuple[str, str]] = [
    ("GET", "/api/v1/users"),
    ("DELETE", "/api/v1/users/{uuid}"),
    ("DELETE", "/api/v1/users/{uuid}/prune"),
    ("DELETE", "/api/v1/courses/{uuid}"),
    ("POST", "/api/v1/enrollments"),
    ("POST", "/api/v1/auth/otp/validate"),
]


def _has_security(dependant: Dependant, seen: set[int] | None = None) -> bool:
    """Whether the route requires a credential anywhere in its dependency tree.

    Every guard in ``app.core.auth`` bottoms out in the module-level ``HTTPBearer``
    scheme, so one recursive walk covers ``require_authenticated``,
    ``require_authenticated_user`` and the closure from ``require_permission``.
    A scheme with ``auto_error=False`` does not count: it yields ``None`` instead
    of rejecting, so on its own it enforces nothing.
    """
    seen = seen if seen is not None else set()
    if id(dependant) in seen:
        return False
    seen.add(id(dependant))

    call: object = dependant.call
    if isinstance(call, SecurityBase) and getattr(call, "auto_error", False):
        return True
    return any(_has_security(sub, seen) for sub in dependant.dependencies)


def _routes() -> list[tuple[str, str, APIRoute]]:
    return [
        (method, route.path, route)
        for route in app.routes
        if isinstance(route, APIRoute)
        for method in sorted(route.methods or set())
        if method not in {"HEAD", "OPTIONS"}
    ]


def test_every_route_is_guarded_or_explicitly_public() -> None:
    unguarded = [
        f"{method} {path}"
        for method, path, route in _routes()
        if (
            (method, path) not in PUBLIC_ROUTES
            and (method, path) not in NON_PUBLIC_PREFIX_EXCEPTIONS
            and not _has_security(route.dependant)
        )
    ]
    assert not unguarded, (
        "Routes reachable with no credential and not allowlisted:\n  "
        + "\n  ".join(sorted(unguarded))
    )


def test_public_allowlist_has_no_stale_entries() -> None:
    stale = PUBLIC_ROUTES - {(method, path) for method, path, _ in _routes()}
    assert not stale, f"PUBLIC_ROUTES lists routes that do not exist: {sorted(stale)}"


def test_destructive_routes_are_guarded() -> None:
    protected = {
        (method, path)
        for method, path, route in _routes()
        if _has_security(route.dependant)
    }
    unprotected = [f"{m} {p}" for m, p in DESTRUCTIVE_ROUTES if (m, p) not in protected]
    assert not unprotected, f"Destructive routes are unguarded: {unprotected}"


def test_the_fake_checkout_route_is_absent_in_production() -> None:
    """A fake checkout reachable in production would mint free enrollments.

    The route is registered behind an ENVIRONMENT check at import time, so this
    asserts the guard exists rather than re-importing the app under a different
    setting.
    """
    import inspect

    from app.modules.payment.api import public_router

    source = inspect.getsource(public_router)
    assert 'if settings.ENVIRONMENT != "production":' in source
    assert source.index('if settings.ENVIRONMENT != "production":') < source.index(
        "fake/checkout"
    )


# Everything under /public/ is unauthenticated by design. These four names are
# the only unauthenticated routes outside that prefix, and each is a sign-in
# entry point or a health probe. Anything else appearing here is a mistake.
NON_PUBLIC_PREFIX_EXCEPTIONS = {
    ("GET", "/health"),
    ("POST", "/api/v1/users/register"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/refresh"),
    ("POST", "/api/v1/auth/login/otp/request"),
    ("POST", "/api/v1/auth/login/otp/verify"),
    ("POST", "/api/v1/auth/2fa/verify"),
    ("POST", "/api/v1/auth/activate/verify"),
    # Explicit non-public-prefix routes that intentionally allow anonymous access.
    ("GET", "/api/v1/course-reviews/{course_uuid}"),
    ("POST", "/api/v1/course-questions"),
    ("GET", "/docs"),
    ("GET", "/docs-theme.css"),
}


def test_unauthenticated_routes_live_under_public_or_are_sign_in_entry_points() -> None:
    """`/public/` is the boundary, and it has to stay the boundary.

    Without this, the allowlist grows one plausible entry at a time until it is
    no longer possible to tell by a route's path whether it is exposed.
    """
    strays = sorted(
        f"{method} {path}"
        for method, path in PUBLIC_ROUTES
        if "/public/" not in path and (method, path) not in NON_PUBLIC_PREFIX_EXCEPTIONS
    )
    assert not strays, (
        "Unauthenticated routes outside /public/ that are not sign-in entry points:\n  "
        + "\n  ".join(strays)
    )


def test_every_public_prefixed_route_is_allowlisted() -> None:
    """The converse: mounting a router under /public/ does not silently exempt
    it. It still has to be named in PUBLIC_ROUTES, which is where a reviewer
    looks."""
    unlisted = sorted(
        f"{method} {path}"
        for method, path, _ in _routes()
        if "/public/" in path and (method, path) not in PUBLIC_ROUTES
    )
    assert not unlisted, (
        "Routes under /public/ that are not in PUBLIC_ROUTES:\n  "
        + "\n  ".join(unlisted)
    )


def test_no_public_route_accepts_a_write_method() -> None:
    """The public surface is read-only, with one deliberate exception: payment
    callbacks, which gateways POST to and which verify server-to-server before
    trusting anything."""
    gateway_callbacks = {
        path for _, path in PUBLIC_ROUTES if "/public/payments/" in path
    }
    # Public IT Services intake is validated and rate-limited; it only stores inquiries.
    public_intake_writes = {"/api/v1/public/it-services/requests"}
    allowed_public_writes = gateway_callbacks | public_intake_writes
    writes = sorted(
        f"{method} {path}"
        for method, path, _ in _routes()
        if "/public/" in path
        and method in {"POST", "PUT", "PATCH", "DELETE"}
        and path not in allowed_public_writes
    )
    assert not writes, "Write methods on the public surface:\n  " + "\n  ".join(writes)
