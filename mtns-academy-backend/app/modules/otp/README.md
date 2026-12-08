# OTP Module

## Business Logic

Generic one-time-password infrastructure used by other modules for step-up verification. It has no knowledge of *why* an OTP is being generated — callers pass an `OtpType` (`login-otp`, `password-reset-otp`, `email-verify-otp`, `phone-verify-otp`) and a `user_uuid`.

- Each `OtpType` has its own **length** (all currently 6 digits) and **expiry** (`OTP_EXPIRY_SECONDS`: login 300s, password reset 600s, email/phone verify 3600s), defined centrally in `domain/value_objects.py`.
- **Generation**: a cryptographically-secure numeric code is generated (`secrets.randbelow` per digit, avoiding leading-zero bias), hashed with Argon2id for DB storage, and the plain code is cached in Redis (`otp:{user_uuid}:{otp_type}`) with a TTL matching the OTP's expiry — this cache entry is the fast path for validation.
- **Validation** has a fast path and a fallback: first check Redis for a matching plain-text code (cheap, common case); if that misses, fall back to loading the latest OTP row from the DB and verify the Argon2 hash. The fallback path distinguishes three failure modes: no OTP found (`InvalidOtpError`), found but expired (`OtpExpiredError`), found but already consumed (`OtpAlreadyUsedError`).
- **Consumption is one-shot**: on success the OTP is marked used in the DB and its cache entry is deleted — a code cannot be validated twice, regardless of which path was taken.
- `find_latest_by_user_and_type` deliberately ignores expiry/usage status so the fallback path can distinguish "no such OTP ever existed" from "it existed but is stale/used" for accurate error reporting.

## Technical Documentation

The public API surface is deliberately thin: `api/router.py` exposes only `/validate`, since OTP *generation* is always triggered by another module's use case (auth's activation flow, or an event handler reacting to login) rather than called directly by a client. `ValidateOtpUseCase`/`GenerateOtpUseCase` operate on the `OneTimePassword` entity through `IOtpRepository`, persisted via `SQLAlchemyOtpRepository`, with Redis (`ICacheService`) as the fast-path cache and `IEventBus` for event publication.

**Key domain objects**
- `OneTimePassword` (entity): `user_uuid`, `otp_type`, `code_hash`, `is_used`, `expires_at`. `is_expired` is a computed property; `mark_used()` flips `is_used`.
- `OtpType` (enum): `login-otp`, `password-reset-otp`, `email-verify-otp`, `phone-verify-otp`.
- `OtpCode` (value object): validates a code is a 4-8 digit numeric string.
- `domain/exceptions.py`: `OtpError` (base), `InvalidOtpError`, `OtpExpiredError`, `OtpAlreadyUsedError`.

**API endpoints** (prefix `/auth/otp`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `/validate` | none | Validate an OTP code for a user+type |

No guard is applied — this is intentional, since OTP validation is itself often a step in establishing identity (e.g. login-OTP or pre-activation flows) before a full session exists.

**Cross-module dependencies**: none in the domain/use-case layers. At the infrastructure layer, `infrastructure/persistence/models.py` imports `UserModel` from the `user` module to declare the FK relationship (`otp.user_uuid -> users`). `infrastructure/event_handlers.py` imports the `auth` module's `UserLoggedInEvent` to subscribe to it (see Events below).

## Events

**Publishes** (`domain/events.py`):

| Event | When | Payload |
|---|---|---|
| `OtpGeneratedEvent` | After `GenerateOtpUseCase` persists and caches a new OTP | `user_uuid`, `otp_type`, `otp_uuid` |
| `OtpValidatedEvent` | After `ValidateOtpUseCase` successfully validates and consumes an OTP (both fast-path and fallback-path) | `user_uuid`, `otp_type`, `otp_uuid` |

Neither event currently has a registered subscriber anywhere in the codebase (not wired in `app/main.py`).

**Subscribes to** (`infrastructure/event_handlers.py`, `create_generate_login_otp_handler`): the `auth` module's `UserLoggedInEvent`. On every successful login, opens its own DB session, generates a `login-otp` OTP for the user, commits, and emails the code via `send_otp_email` (email failures are logged but swallowed, not raised). Wired in `app/main.py`'s lifespan (`app.state.event_bus.subscribe(UserLoggedInEvent, login_otp_handler)`).
