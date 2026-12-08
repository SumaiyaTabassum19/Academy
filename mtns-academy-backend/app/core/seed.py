"""Startup seeding: create the first superuser, RBAC permissions, roles, and assignments.

Runs inside the application lifespan before yielding to ensure the
superuser and full RBAC hierarchy exist before the first request arrives.
"""

from app.core.database import AsyncSessionLocal
from app.core.hasher import get_password_hash
from app.core.settings import settings
from app.modules.rbac.domain.entities import Permission, Role
from app.modules.rbac.infrastructure.persistence.repository import (
    SQLAlchemyRbacRepository,
)
from app.modules.user.domain.entities import User, UserStatus
from app.modules.user.domain.value_objects import Email, HashedPassword, PhoneNumber
from app.modules.user.infrastructure.persistence.repository import (
    SQLAlchemyUserRepository,
)

# All permissions referenced by require_permission(...) guards in the codebase.
# Format: resource:action Ã¢â‚¬â€ kept in sync with router decorators.
_SEED_PERMISSIONS: list[tuple[str, str, str]] = [
    ("it_service_catalog:list", "it_service_catalog", "list"),
    ("it_service_catalog:create", "it_service_catalog", "create"),
    ("it_service_catalog:update", "it_service_catalog", "update"),
    ("it_service_catalog:delete", "it_service_catalog", "delete"),
    ("rd_service_catalog:list", "rd_service_catalog", "list"),
    ("rd_service_catalog:create", "rd_service_catalog", "create"),
    ("rd_service_catalog:update", "rd_service_catalog", "update"),
    ("rd_service_catalog:delete", "rd_service_catalog", "delete"),    ("it_service_request:list", "it_service_request", "list"),
    ("it_service_request:read", "it_service_request", "read"),
    ("it_service_request:update", "it_service_request", "update"),
    ("rd_service_request:list", "rd_service_request", "list"),
    ("rd_service_request:read", "rd_service_request", "read"),
    ("rd_service_request:update", "rd_service_request", "update"),
    ("rd_service_project:manage", "rd_service_project", "manage"),
    ("it_service_project:manage", "it_service_project", "manage"),
    # RBAC management
    ("rbac:permission:create", "rbac", "create"),
    ("rbac:permission:list", "rbac", "list"),
    ("rbac:role:create", "rbac", "create"),
    ("rbac:role:list", "rbac", "list"),
    ("rbac:role:read", "rbac", "read"),
    ("rbac:role:update", "rbac", "update"),
    ("rbac:role:assign_permission", "rbac", "assign_permission"),
    ("rbac:role:revoke_permission", "rbac", "revoke_permission"),
    ("rbac:role:read_permissions", "rbac", "read_permissions"),
    ("rbac:role:assign_user", "rbac", "assign_user"),
    ("rbac:role:revoke_user", "rbac", "revoke_user"),
    ("rbac:user:read_permissions", "rbac", "read_permissions"),
    ("rbac:user:read_roles", "rbac", "read_roles"),
    ("rbac:user:check_permission", "rbac", "check_permission"),
    # User module
    ("user:create", "user", "create"),
    ("user:read", "user", "read"),
    ("user:list", "user", "list"),
    ("user:update", "user", "update"),
    ("user:delete", "user", "delete"),
    ("user:prune", "user", "prune"),
    # Course module
    ("course:create", "course", "create"),
    ("course:read", "course", "read"),
    ("course:list", "course", "list"),
    ("course:update", "course", "update"),
    ("course:delete", "course", "delete"),
    # Course category module
    ("course_category:create", "course_category", "create"),
    ("course_category:read", "course_category", "read"),
    ("course_category:list", "course_category", "list"),
    ("course_category:update", "course_category", "update"),
    ("course_category:delete", "course_category", "delete"),
    # Course pricing
    ("course_price:create", "course_price", "create"),
    ("course_price:read", "course_price", "read"),
    ("course_price:update", "course_price", "update"),
    ("course_price:delete", "course_price", "delete"),
    # Course enrollment module
    ("course_enrollment:create", "course_enrollment", "create"),
    ("course_enrollment:read", "course_enrollment", "read"),
    ("course_enrollment:list", "course_enrollment", "list"),
    ("course_enrollment:update", "course_enrollment", "update"),
    ("course_enrollment:cancel", "course_enrollment", "cancel"),
    # Email provider administration
    ("email:manage", "email", "manage"),
    # Notification module
    ("notification:list_own", "notification", "list_own"),
    ("notification:mark_read", "notification", "mark_read"),
    ("notification:send", "notification", "send"),
    # Payment module
    ("payment:create", "payment", "create"),
    ("payment:read", "payment", "read"),
    ("payment:list", "payment", "list"),
    ("payment:refund", "payment", "refund"),
    ("payment:reconcile", "payment", "reconcile"),
    # Announcement module
    ("announcement:create", "announcement", "create"),
    ("announcement:read", "announcement", "read"),
    ("announcement:list", "announcement", "list"),
    ("announcement:update", "announcement", "update"),
    ("announcement:publish", "announcement", "publish"),
    ("announcement:delete", "announcement", "delete"),
    # Blog module. `blog:moderate` is not a route guard -- it is what lets an
    # editor act on someone else's post, checked inside the blog handlers.
    ("blog:create", "blog", "create"),
    ("blog:read", "blog", "read"),
    ("blog:list", "blog", "list"),
    ("blog:update", "blog", "update"),
    ("blog:publish", "blog", "publish"),
    ("blog:delete", "blog", "delete"),
    ("blog:moderate", "blog", "moderate"),
    ("blog_category:create", "blog_category", "create"),
    ("blog_category:list", "blog_category", "list"),
    ("blog_category:update", "blog_category", "update"),
    ("blog_category:delete", "blog_category", "delete"),
    # Session module
    ("session:list", "session", "list"),
    ("session:read", "session", "read"),
    ("session:revoke", "session", "revoke"),
    # Counseling module
    ("counseling:slot:create", "counseling", "create"),
    ("counseling:slot:list", "counseling", "list"),
    ("counseling:slot:read", "counseling", "read"),
    ("counseling:slot:cancel", "counseling", "cancel"),
    ("counseling:slot:update", "counseling", "update"),
    ("counseling:slot:delete", "counseling", "delete"),
    ("counseling:booking:apply", "counseling", "apply"),
    ("counseling:booking:list_own", "counseling", "list_own"),
    ("counseling:booking:list", "counseling", "list"),
    ("counseling:booking:approve", "counseling", "approve"),
    ("counseling:booking:reject", "counseling", "reject"),
    ("counseling:booking:cancel", "counseling", "cancel"),
    ("counseling_package:list", "counseling_package", "list"),
    ("counseling_package:manage", "counseling_package", "manage"),
    ("consultancy_profile:manage", "consultancy_profile", "manage"),
    ("consultancy_profile:manage_own", "consultancy_profile", "manage_own"),
    ("consultancy_service:list", "consultancy_service", "list"),
    ("consultancy_service:manage", "consultancy_service", "manage"),
    ("consultancy_service:manage_own", "consultancy_service", "manage_own"),
    ("consultancy_request:create", "consultancy_request", "create"),
    ("consultancy_request:list_own", "consultancy_request", "list_own"),
    ("consultancy_request:read_own", "consultancy_request", "read_own"),
    ("consultancy_request:list_assigned", "consultancy_request", "list_assigned"),
    ("consultancy_request:read_assigned", "consultancy_request", "read_assigned"),
    ("consultancy_request:update_assigned", "consultancy_request", "update_assigned"),
    ("consultancy_request:list", "consultancy_request", "list"),
    ("consultancy_request:assign", "consultancy_request", "assign"),
]

_SUPERADMIN_ROLE_NAME = "superadmin"

_ADDITIONAL_ROLES: list[tuple[str, str, list[str]]] = [
    (
        "student",
        "Enrolled learner.",
        [
            "course:read",
            "course:list",
            "course_category:read",
            "course_category:list",
            "course_price:read",
            "course_enrollment:create",
            "course_enrollment:read",
            "course_enrollment:list",
            "course_enrollment:cancel",
            "payment:create",
            "announcement:read",
            "announcement:list",
            "counseling:slot:list",
            "counseling_package:list",
            "counseling:slot:read",
            "counseling:booking:apply",
            "counseling:booking:list_own",
            "counseling:booking:cancel",
            "consultancy_service:list",
            "consultancy_request:create",
            "consultancy_request:list_own",
            "consultancy_request:read_own",
            "it_service_request:list",
            "it_service_request:read",
            "rd_service_request:list",
            "rd_service_request:read",
        ],
    ),
    (
        "instructor",
        "Course instructor. Course and enrollment reads are scoped to their own courses in the use case layer.",
        [
            "course:create",
            "course:read",
            "course:list",
            "course:update",
            "course:delete",
            "course_category:read",
            "course_category:list",
            "course_price:read",
            "course_enrollment:read",
            "course_enrollment:list",
            "announcement:create",
            "announcement:read",
            "announcement:list",
            "announcement:update",
            "counseling:slot:create",
            "counseling:slot:list",
            "counseling_package:list",
            "counseling_package:manage",
            "counseling:slot:read",
            "counseling:slot:cancel",
            "counseling:slot:update",
            "counseling:slot:delete",
            "counseling:booking:list",
            "counseling:booking:approve",
            "counseling:booking:reject",
            "counseling:booking:cancel",
            "consultancy_profile:manage_own",
            "consultancy_service:list",
            "consultancy_service:manage_own",
            "consultancy_request:list_assigned",
            "consultancy_request:read_assigned",
            "consultancy_request:update_assigned",
        ],
    ),
    (
        "teaching_assistant",
        "Assists an instructor on their courses. Mirrors instructor minus course creation and deletion.",
        [
            "course:read",
            "course:list",
            "course:update",
            "course_category:read",
            "course_category:list",
            "course_price:read",
            "course_enrollment:read",
            "course_enrollment:list",
            "announcement:create",
            "announcement:read",
            "announcement:list",
            "announcement:update",
            "counseling:slot:list",
            "counseling_package:list",
            "counseling:slot:read",
            "counseling:booking:list",
            "counseling:booking:approve",
            "counseling:booking:reject",
        ],
    ),
    (
        "moderator",
        "Content review and read-only oversight. No deletes, no RBAC writes, no user mutation.",
        [
            "course:read",
            "course:list",
            "course:update",
            "course_category:create",
            "course_category:read",
            "course_category:list",
            "course_category:update",
            "course_enrollment:read",
            "course_enrollment:list",
            "announcement:create",
            "announcement:read",
            "announcement:list",
            "announcement:update",
            "announcement:publish",
            "blog:create",
            "blog:read",
            "blog:list",
            "blog:update",
            "blog:publish",
            "blog:moderate",
            "blog_category:create",
            "blog_category:list",
            "blog_category:update",
            "counseling:slot:list",
            "counseling_package:list",
            "counseling:slot:read",
            "counseling:booking:list",
            "user:read",
            "user:list",
            "payment:read",
            "payment:list",
            "notification:send",
            "rbac:role:list",
            "rbac:role:read",
            "rbac:permission:list",
            "rbac:user:read_roles",
            "rbac:user:read_permissions",
        ],
    ),
    (
        "admin",
        "Full operational access. Excludes the two irreversible actions reserved for superadmin.",
        [
            name
            for name, _resource, _action in _SEED_PERMISSIONS
            # user:prune destroys a user permanently and rbac:permission:create
            # mints new authority; both stay with superadmin only.
            if name not in {"user:prune", "rbac:permission:create"}
        ],
    ),
]


async def seed_superuser() -> None:
    """Bootstrap the entire RBAC system and first superuser.

    Idempotent: safely re-runs on every startup. Skips anything that
    already exists.
    """
    email = settings.FIRST_SUPERUSER_EMAIL
    password = settings.FIRST_SUPERUSER_PASSWORD
    username = settings.FIRST_SUPERUSER_USERNAME
    phone = settings.FIRST_SUPERUSER_PHONE_NUMBER

    if not email or not password:
        return

    async with AsyncSessionLocal() as session:
        user_repo = SQLAlchemyUserRepository(session)
        rbac_repo = SQLAlchemyRbacRepository(session)

        # 1. Seed permissions (idempotent)
        permission_map: dict[str, Permission] = {}
        for name, resource, action in _SEED_PERMISSIONS:
            existing = await rbac_repo.get_permission_by_name(name)
            if existing:
                permission_map[name] = existing
            else:
                perm = await rbac_repo.create_permission(
                    Permission(name=name, resource=resource, action=action)
                )
                permission_map[name] = perm

        # 2. Seed superadmin role (idempotent)
        superadmin_role = await rbac_repo.get_role_by_name(_SUPERADMIN_ROLE_NAME)
        if not superadmin_role:
            superadmin_role = await rbac_repo.create_role(
                Role(name=_SUPERADMIN_ROLE_NAME, description="Full system access.")
            )

        # 3. Assign all permissions to superadmin role (idempotent)
        assert superadmin_role.id is not None
        for perm in permission_map.values():
            assert perm.id is not None
            await rbac_repo.assign_permission_to_role(superadmin_role.id, perm.id)

        # 4. Seed superuser (idempotent)
        email_vo = Email(str(email))
        superuser = await user_repo.get_by_email(email_vo)
        if not superuser:
            superuser = User(
                email=email_vo,
                hashed_password=HashedPassword(get_password_hash(password)),
                username=username or "admin",
                phone_number=PhoneNumber(phone or "+1234567890"),
                first_name="Super",
                last_name="Admin",
                status=UserStatus.ACTIVE,
                is_superuser=True,
            )
            superuser = await user_repo.create(superuser)

        # 5. Assign superadmin role to superuser (idempotent)
        assert superuser.id is not None
        await rbac_repo.assign_role_to_user(superuser.id, superadmin_role.id)

        # 6. Seed additional roles and their permission assignments (idempotent)
        for role_name, description, perm_names in _ADDITIONAL_ROLES:
            role = await rbac_repo.get_role_by_name(role_name)
            if not role:
                role = await rbac_repo.create_role(
                    Role(name=role_name, description=description)
                )

            assert role.id is not None
            for perm_name in perm_names:
                permission = permission_map[perm_name]
                assert permission.id is not None
                await rbac_repo.assign_permission_to_role(role.id, permission.id)

        await session.commit()

