# Announcement Module

## Business Logic

Manages platform announcements — messages broadcast to different audiences depending on where they should surface in the product.

- **Scope** decides the audience/placement: `global`, `course_only` (tied to a specific course), `student_dashboard`, or `admin_dashboard`. A `course_only` announcement is invalid without a `course_id` — enforced by `Announcement.validate_scope()`, both on create and on update.
- **Status lifecycle**: `draft` -> `scheduled` -> `published`.
  - Creating with a future `publish_at` puts the announcement in `scheduled` state (`publish_at` is only honored if it's strictly in the future at creation time; a past/absent value leaves it `draft`).
  - `publish()` moves it to `published` and stamps `published_at` (only if not already set). Publishing an already-published announcement raises `AnnouncementAlreadyPublishedError`.
  - **Once published, an announcement is immutable** — `UpdateAnnouncementUseCase` refuses any edit to a published announcement (`AnnouncementAlreadyPublishedError`).
- Deletion is a hard delete via the repository (`repo.delete`); there is no soft-delete/undo semantics visible at this layer.
- `course_id` is stored as a plain integer and is **not** validated against the `course` module — no foreign-key style existence check is performed here.

## Technical Documentation

A request enters through `api/router.py`, which builds a CQRS command/query from the Pydantic request schema and hands it to a use case in `use_cases/`. Use cases operate purely on the `Announcement` domain entity/`IAnnouncementRepository` interface, persist through `infrastructure/persistence/repository.py` (`SQLAlchemyAnnouncementRepository`), and publish domain events via `IEventBus` after a successful write. Domain-level exceptions raised in `domain/exceptions.py` are translated to `AppException` (HTTP code + status) in the router via a local `DOMAIN_TO_APP` map.

**Key entities/value objects**
- `Announcement` (domain entity): `title`, `body`, `scope`, `course_id`, `announcer_id`, `status`, `published_at`. Invariant: `scope == COURSE_ONLY` requires `course_id`.
- `AnnouncementScope` (enum): `global`, `course_only`, `student_dashboard`, `admin_dashboard`.
- `AnnouncementStatus` (enum): `draft`, `scheduled`, `published`.

**API endpoints** (prefix `/announcements`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `/` | none | Create an announcement |
| GET | `/` | none | List announcements (filter by scope/status/course_id, paginated) |
| GET | `/{uuid}` | none | Get an announcement by UUID |
| PATCH | `/{uuid}` | none | Update a non-published announcement |
| POST | `/{uuid}/publish` | none | Publish an announcement |
| DELETE | `/{uuid}` | none | Delete an announcement |

No endpoint in this router applies `require_authenticated_user` or `require_permission` — all routes are open at the router level.

**Cross-module dependencies**: none. The module has zero imports from other `app.modules.*` packages; `course_id`/`announcer_id` are opaque integers.

## Events

**Publishes** (`domain/events.py`), all published after the corresponding repository write succeeds:

| Event | When | Payload |
|---|---|---|
| `AnnouncementCreatedEvent` | After `CreateAnnouncementUseCase` persists a new announcement | `announcement_uuid`, `title`, `scope` |
| `AnnouncementUpdatedEvent` | After `UpdateAnnouncementUseCase` persists changes | `announcement_uuid`, `title` |
| `AnnouncementPublishedEvent` | After `PublishAnnouncementUseCase` transitions status to `published` | `announcement_uuid`, `title` |

**Subscribes to**: none. This module has no `infrastructure/event_handlers.py`, and none of these three events have any registered subscriber in `app/main.py` — they are published but currently have no consumer anywhere in the codebase.
