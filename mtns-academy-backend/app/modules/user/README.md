# User Module

## Business Logic

Owns the core user identity record — registration and lifecycle/status administration. Login, sessions, and "my own profile" live in the `auth` module; this module is the system-of-record and the admin-facing CRUD surface.

- **Registration** enforces: `password == password2`; password strength (`PlainPassword` value object — min 8 chars, at least one uppercase, at least one special character) surfaced as `WeakPasswordError`; valid E.164 phone number (`PhoneNumber` value object) surfaced as `InvalidPhoneNumberError`; and email uniqueness (`UserAlreadyExistsError`). New users start in `pending_verification` status (see `auth`'s activation flow to reach `active`).
- **Status lifecycle**: `pending_verification` -> `active` -> `inactive`/`suspended`, modeled by behavior methods on `User` (`verify()`, `deactivate()`, `suspend()`, `soft_delete()`, `restore()`). `verify()` guards against double-verification (raises `ValueError` if not currently `pending_verification`).
- **The generic status-update endpoint cannot set `inactive`** — `UpdateUserStatusUseCase` explicitly rejects that transition with `CannotUpdateToInactiveError`, forcing callers to use the dedicated delete endpoint instead. This keeps "inactive" semantically tied to soft-deletion rather than being a freely settable status.
- **Soft delete vs. prune**: `DELETE /{uuid}` soft-deletes (`status -> inactive`, `deleted_at` stamped) and is reversible via `PATCH /by-uuid/{uuid}/restore`, which resets to `pending_verification` and clears `deleted_at`. `DELETE /{uuid}/prune` is a **permanent, irreversible** hard delete from the database — a materially different and more dangerous operation exposed at a very similar-looking path.
- `restore_user` requires the user to actually be soft-deleted (`deleted_at is not None`); restoring a never-deleted user raises `UserNotDeletedError`.
- `list_all` excludes soft-deleted users by default; `include_deleted=True` opts back in.

## Technical Documentation

`api/router.py` builds CQRS commands/queries from request schemas and delegates to `use_cases/`, which enforce validation/uniqueness rules, mutate the `User` domain entity via its behavior methods, and persist through `infrastructure/persistence/repository.py` (`SQLAlchemyUserRepository`). Every mutating use case publishes an event via `IEventBus` after the write succeeds. Domain exceptions are mapped to `AppException` via the router's `DOMAIN_TO_APP` table.

**Key domain objects**
- `User` (entity): `email`, `hashed_password`, `phone_number`, `username`, `first_name`, `last_name`, `status`, `is_superuser`, `deleted_at`. Behavior: `verify()`, `deactivate()`, `suspend()`, `soft_delete(deleted_at)`, `restore()`.
- `UserStatus` (enum): `pending_verification`, `active`, `inactive`, `suspended`.
- Value objects (`domain/value_objects.py`): `Email` (regex-validated), `HashedPassword` (marker type, never holds plaintext), `PlainPassword` (enforces strength rules at construction so the rule applies regardless of call site), `PhoneNumber` (E.164 format).
- `domain/exception.py`: `UserAlreadyExistsError`, `UserNotFoundError`, `InvalidCredentialsError`, `InvalidOTPError`, `CannotUpdateToInactiveError`, `UserNotDeletedError`, `PasswordsDoNotMatchError`, `WeakPasswordError`, `InvalidPhoneNumberError`. (Some of these, e.g. `InvalidCredentialsError`/`InvalidOTPError`, are legacy/unused here now that `auth` and `otp` own those concerns via their own exception types.)

**API endpoints** (prefix `/users`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `/register` | none | Register a new user |
| PATCH | `/{uuid}/status` | none | Update status (any value except `inactive`) |
| DELETE | `/{uuid}` | none | Soft-delete a user |
| DELETE | `/{uuid}/prune` | none | Permanently delete a user |
| GET | `/by-uuid/{uuid}` | none | Get user by UUID |
| GET | `/by-username/{username}` | none | Get user by username |
| GET | `/by-email/{email}` | none | Get user by email |
| PATCH | `/by-uuid/{uuid}/restore` | none | Restore a soft-deleted user |
| GET | `` | none | List users (filter by status/include_deleted, paginated) |

No endpoint applies `require_authenticated_user` or `require_permission`, despite the RBAC seed catalog (`app/core/seed.py`) defining `user:create`/`user:read`/`user:update`/`user:delete` permissions — none of those permission strings are currently referenced by a `require_permission(...)` call anywhere in this router.

**Cross-module dependencies**: none. This module has zero imports from other `app.modules.*` packages — it is the identity source that `auth`, `course_enrollment`, `otp`, and `rbac` all depend on, not the reverse.

## Events

**Publishes** (`domain/events.py`):

| Event | When | Payload |
|---|---|---|
| `UserRegisteredEvent` | After `RegisterUserUseCase` persists a new user | `email`, `username`, `phone_number`, `first_name`, `last_name` |
| `UserUpdatedEvent` | After any user mutation — status update, soft-delete, prune, restore | `user_uuid`, `email` |

`UserRegisteredEvent` currently has no production subscriber anywhere in the codebase (only referenced in this module's own tests). `UserUpdatedEvent` is consumed outside this module — see Subscribes below.

**Subscribes to**: none. This module has no `infrastructure/event_handlers.py`.

Cross-reference: `UserUpdatedEvent` (published here) is subscribed to by the `auth` module (`create_invalidate_user_caches_handler`, wired in `app/main.py`) to invalidate its own `profile:*`/`auth:credentials:*` cache keys — the handler lives in `auth`, not here, to avoid this module needing to know about `auth`'s cache key naming.
