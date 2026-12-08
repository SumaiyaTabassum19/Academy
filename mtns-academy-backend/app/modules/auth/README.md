# Auth Module

## Business Logic

Owns the authentication lifecycle for an already-registered `user` module identity: logging in, issuing/rotating JWTs, logging out, fetching the caller's own profile, and account activation via OTP.

- **Login**: verifies email/password with Argon2id. A `suspended` account is rejected with `AccountSuspendedError`; an `inactive` account is rejected as `InvalidCredentialsError` (deliberately not distinguished from a wrong password, to avoid leaking account state). On success it opportunistically rehashes the password if Argon2 parameters have changed, caches credential data in Redis (`auth:credentials:{email}`, 5 min TTL) to speed up subsequent logins, issues an access+refresh token pair, and publishes `UserLoggedInEvent`.
- **Refresh** implements **token rotation**: the presented refresh token's JTI is immediately blacklisted (added to Redis with the token's remaining TTL) so it cannot be replayed, and a fresh pair is issued. Suspended/inactive/deleted users are rejected even with an otherwise-valid refresh token.
- **Logout** blacklists both the refresh token (from the body) and the current access token (from the `Authorization` header) for the remainder of their natural lifetimes. Expired tokens are silently skipped (already useless); malformed tokens raise `InvalidTokenError`.
- **Profile** returns the caller's own user record (identified by the access token's `sub` claim), cached 5 minutes under `profile:{user_uuid}`.
- **Account activation**: two-step OTP flow — `send_activation_otp` (only allowed while status is `pending_verification`, otherwise `AccountAlreadyActiveError`) generates and emails an OTP via the `otp` module; `activate_account` validates the code and transitions the user to `active` via `User.verify()`, then publishes `UserUpdatedEvent`.
- Non-obvious behavior: `require_authenticated` (identity-only, no DB status check) vs. `require_authenticated_user` (full entity lookup, checks the account isn't suspended/inactive) are two distinct guards with different strictness — most auth endpoints intentionally use the lighter `require_authenticated`.

## Technical Documentation

Requests flow `api/router.py` -> a use case in `use_cases/` -> domain exceptions in `domain/exception.py` (mapped to `AppException` via the shared `AUTH_EXCEPTIONS` table) -> infrastructure (JWT service, Redis cache, and the `user`/`otp` modules' repositories, all injected as constructor dependencies). Auth itself owns no persistence models or ORM mapper — it is a pure orchestration layer over the `user` and `otp` modules plus `core/jwt.py` (`JWTService`) and `core/cache.py` (`ICacheService`). `app/modules/auth/api/dependencies.py` is also the canonical home of the `require_authenticated`, `require_authenticated_user`, and `require_permission` guards, re-exported for other modules via `app/core/auth.py`.

**Key domain objects**
- Domain events in `domain/events.py`: `UserLoggedInEvent`, `UserRefreshedTokenEvent`, `UserLoggedOutEvent`.
- `domain/exception.py` defines all auth failure modes (`InvalidCredentialsError`, `TokenExpiredError`, `TokenBlacklistedError`, `InvalidTokenError`, `AccountSuspendedError`, `AccountInactiveError`, `UserNotFoundError`, `AccountAlreadyActiveError`, `PermissionDeniedError`) plus the single source-of-truth `AUTH_EXCEPTIONS` map to (code, HTTP status).
- No `domain/entities.py` — auth reuses the `User` entity from the `user` module rather than defining its own.

**API endpoints** (prefix `/auth`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `/login` | none | Authenticate with email/password, issue token pair |
| POST | `/refresh` | none | Rotate a refresh token for a new token pair |
| POST | `/logout` | `security` (Bearer, for access token) + refresh token in body | Blacklist both tokens |
| GET | `/profile` | `require_authenticated` | Get caller's own profile |
| POST | `/activate/send-otp` | `require_authenticated` | Send an activation OTP email |
| POST | `/activate/verify` | `require_authenticated` | Verify OTP and activate the account |

**Cross-module dependencies**: `user` (identity source — `User`, `UserStatus`, `IUserRepository`, value objects `Email`/`HashedPassword`/`PhoneNumber`); `otp` (`GenerateOtpUseCase`/`ValidateOtpUseCase`, `OtpType`, `IOtpRepository` — powers activation OTPs); `rbac` (`IRbacRepository`/`SQLAlchemyRbacRepository` — used inside `require_permission` to look up a user's permissions, cached 5 minutes per user).

## Events

**Publishes** (`domain/events.py`):

| Event | When | Payload |
|---|---|---|
| `UserLoggedInEvent` | After a successful login | `user_uuid`, `email` |
| `UserRefreshedTokenEvent` | After a refresh token is rotated | `user_uuid`, `old_jti`, `new_jti` |
| `UserLoggedOutEvent` | After logout blacklists the tokens (only if a user identity could be resolved) | `user_uuid`, `jti` (refresh), `access_jti` |

Additionally, `ActivateAccountUseCase` publishes the `user` module's `UserUpdatedEvent` (`user_uuid`, `email`) after activating an account.

**Subscribes to** (`infrastructure/event_handlers.py`, `create_invalidate_user_caches_handler`): the `user` module's `UserUpdatedEvent`. On receipt, deletes the auth-owned cache keys `profile:{user_uuid}` and `auth:credentials:{email}`. This is wired in `app/main.py`'s lifespan rather than by auth publishing the event itself — it keeps the `user` module from needing to know about auth's cache key naming.

`UserLoggedInEvent` is also consumed by the `otp` module (see `otp/README.md`) to auto-generate a login OTP — not handled inside this module.
