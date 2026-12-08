# RBAC Module

## Business Logic

Implements role-based access control: **permissions** (`resource:action` strings, e.g. `rbac:role:create`) are grouped into **roles**, roles are assigned to users, and other modules gate endpoints by checking whether the caller's roles grant a given permission.

- **Permissions** and **roles** are uniquely named — creating a duplicate name raises `PermissionAlreadyExistsError` / `RoleAlreadyExistsError`.
- **Assigning** a role to a user or a permission to a role is idempotent-guarded, not idempotent: assigning something already assigned raises `RoleAlreadyAssignedError` / `PermissionAlreadyAssignedError` rather than silently succeeding. Symmetrically, **revoking** something not currently assigned raises `RoleNotAssignedError` / `PermissionNotAssignedError`.
- Every assignment (`assign_role_to_user`, `assign_permission_to_role`) records **who** performed it and **when** (`assigned_by`, `assigned_at`), exposed via `UserRoleAssignment`/`RolePermissionAssignment` and their corresponding `.../users` and `.../permissions` read endpoints.
- **Superusers bypass all permission checks.** The `require_permission(...)` guard (defined in `auth`, re-exported via `app/core/auth.py`) short-circuits for any `User` with `is_superuser=True` without consulting RBAC at all.
- **Effective permissions are cached per-user** for 5 minutes (`user_permissions:{user_id}` in Redis) inside `require_permission`. Assigning/revoking a role or a role's permissions proactively invalidates that cache for every affected user (via `get_user_ids_for_role`) so changes take effect without waiting out the TTL — this invalidation is done directly by the RBAC use cases (`AssignRoleUseCase`, `RevokeRoleUseCase`, `AssignPermissionToRoleUseCase`, `RevokePermissionFromRoleUseCase`), not via the event bus.
- On startup, `app/core/seed.py` idempotently seeds a fixed permission catalog (spanning `rbac:*`, `user:*`, `course:*`, `course_category:*`, `course_enrollment:*`, `announcement:*`), a `superadmin` role holding all of them, and a first superuser. Notably, **most of those seeded permissions (`user:*`, `course:*`, `course_category:*`, `course_enrollment:*`, `announcement:*`) are not currently referenced by any `require_permission(...)` call** in those modules' routers — only the `rbac:*` permissions are actually enforced anywhere today (see each module's own README).

## Technical Documentation

`api/router.py` builds CQRS commands/queries and delegates to `use_cases/`, which enforce uniqueness/assignment invariants against `IRbacRepository`, mutate `Permission`/`Role` domain entities, and persist via `infrastructure/persistence/repository.py` (`SQLAlchemyRbacRepository`). Several use cases (`AssignRoleUseCase`, `RevokeRoleUseCase`, `AssignPermissionToRoleUseCase`, `RevokePermissionFromRoleUseCase`) additionally take an optional `ICacheService` to invalidate the permission cache. Domain exceptions (all subclassing `RbacError`) are mapped to `AppException` via the shared `RBAC_EXCEPTIONS` table, and `app/main.py` registers a dedicated `rbac_exception_handler` for `RbacError` at the app level.

**Key domain objects**
- `Permission` (entity): `name` (`resource:action`), `description`, `resource`, `action`.
- `Role` (entity): `name`, `description`, `permissions: list[Permission]`.
- `UserRoleAssignment` / `RolePermissionAssignment` (entities): wrap a `Role`/`Permission` with `assigned_by`, `assigned_at` audit metadata.
- `domain/exception.py`: `RbacError` (base), `PermissionNotFoundError`, `PermissionAlreadyExistsError`, `RoleNotFoundError`, `RoleAlreadyExistsError`, `PermissionDeniedError`, `RoleAlreadyAssignedError`, `RoleNotAssignedError`, `PermissionAlreadyAssignedError`, `PermissionNotAssignedError`, plus the `RBAC_EXCEPTIONS` code/status map.

**API endpoints** (prefix `/rbac`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `/permissions` | `require_permission("rbac:permission:create")` | Create a permission |
| GET | `/permissions` | `require_permission("rbac:permission:list")` | List permissions (paginated) |
| POST | `/roles` | `require_permission("rbac:role:create")` | Create a role |
| GET | `/roles` | `require_permission("rbac:role:list")` | List roles (paginated) |
| GET | `/roles/{uuid}` | `require_permission("rbac:role:read")` | Get a role by UUID |
| POST | `/roles/{role_uuid}/permissions` | `require_permission("rbac:role:assign_permission")` + `require_authenticated_user` | Assign a permission to a role |
| DELETE | `/roles/{role_uuid}/permissions` | `require_permission("rbac:role:revoke_permission")` | Revoke a permission from a role |
| GET | `/roles/{role_uuid}/permissions` | `require_permission("rbac:role:read_permissions")` | List a role's permissions with audit metadata |
| POST | `/roles/{role_uuid}/users` | `require_permission("rbac:role:assign_user")` + `require_authenticated_user` | Assign a role to a user |
| DELETE | `/roles/{role_uuid}/users` | `require_permission("rbac:role:revoke_user")` | Revoke a role from a user |
| GET | `/users/{user_id}/permissions` | `require_permission("rbac:user:read_permissions")` | List a user's effective permissions |
| GET | `/users/{user_id}/roles` | `require_permission("rbac:user:read_roles")` | List a user's roles with audit metadata |
| GET | `/users/{user_id}/check` | `require_permission("rbac:user:check_permission")` | Check whether a user has a given permission |

The two "assign" endpoints additionally depend on `require_authenticated_user` (beyond the `require_permission` dependency already applied) purely to capture `current_user.id` as the `assigned_by` audit value — the permission check itself still comes from `require_permission`.

**Cross-module dependencies**: `auth` — reuses `get_cache_service` from `app/modules/auth/api/dependencies.py` for its own dependency wiring, and its `require_permission`/`require_authenticated_user` guards (defined in `auth`, re-exported via `app/core/auth.py`) are what every RBAC endpoint is gated by.

## Events

**Publishes**: `domain/events.py` defines six events — `PermissionCreatedEvent`, `RoleCreatedEvent`, `RoleAssignedEvent`, `RoleRevokedEvent`, `PermissionAssignedToRoleEvent`, `PermissionRevokedFromRoleEvent` — but **none of them are actually published anywhere**. No use case in `use_cases/` imports or calls `event_bus.publish`, and this module's use cases don't even take an `IEventBus` dependency. This looks like scaffolding for future audit/notification hooks that was never wired up.

**Subscribes to**: none. There is no `infrastructure/event_handlers.py` in this module, and nothing in `app/main.py` subscribes an RBAC handler to any event.
