# Course Module

## Business Logic

Represents a course catalog entry — the thing students eventually enroll in (see `course_enrollment`).

- Every course belongs to one or more **categories** (`category_ids`); creation and category-changing updates re-validate each category ID against the `course_category` module and reject with `InvalidCourseCategoryError` if any doesn't exist.
- **Name uniqueness** is enforced indirectly through a **slug**: `slug = slugify(name)` must be unique. Creating or renaming to a slug that collides with another course raises `CourseAlreadyExistsError`.
- **Status lifecycle**: `draft` -> `published` -> `archived`, plus `revert_to_draft()` back to `draft`. `publish()` also flips `is_published = True` and stamps `published_at` once (idempotent — won't overwrite an existing `published_at`). Status transitions are exposed via the generic `PATCH` update endpoint's `status` field rather than dedicated action endpoints (contrast with `announcement`/`course_enrollment`, which have explicit `/publish` and `/cancel` actions).
- The `content` field stores a structured curriculum (modules -> classes -> topics) as JSON; the API schema layer (`CurriculumModule`/`CurriculumClass`/`CurriculumTopic`) validates its shape but the domain entity treats it as an opaque JSON dict.
- `instructor`, `created_by`, and `teaching_assistant` are stored as raw user IDs and are **not** validated against the `user` module — no existence check is performed.
- Deletion is a hard delete via the repository; the deleted course snapshot is returned in the response but nothing prevents deleting a course with active enrollments (no cascade check here).

## Technical Documentation

`api/router.py` builds a CQRS command/query from the request schema and delegates to a use case; use cases in `use_cases/` enforce category validation and slug uniqueness against `ICourseRepository`/`ICourseCategoryRepository`, mutate the `Course` domain entity, and persist via `infrastructure/persistence/repository.py` (`SQLAlchemyCourseRepository`). Domain exceptions are mapped to `AppException` in the router's `DOMAIN_TO_APP` table. This module has no `domain/events.py` and publishes nothing.

**Key domain objects**
- `Course` (entity): `name`, `slug`, `description`, `category_ids`/`category_names`, `instructor`, `created_by`, `teaching_assistant`, `content`, `duration`, `demo_video_url`, `published_at`, `is_published`, `status`, `meta`. Behavior: `publish()`, `archive()`, `revert_to_draft()`.
- `CourseStatus` (enum): `draft`, `published`, `archived`.
- `domain/exceptions.py`: `CourseNotFoundError`, `CourseAlreadyExistsError`, `InvalidCourseCategoryError`, `InvalidCourseStatusTransitionError` — note the last one is defined and mapped to a 422 in the router, but nothing in `Course`'s current transition methods (`publish`/`archive`/`revert_to_draft`) actually raises it; the `except ValueError` guard around status transitions in `UpdateCourseUseCase` is currently unreachable dead code.

**API endpoints** (prefix `/courses`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `` | none | Create a course |
| GET | `` | none | List courses (filter by category/status, paginated) |
| GET | `/{uuid}` | none | Get a course by UUID |
| PATCH | `/{uuid}` | none | Update a course (including status transitions) |
| DELETE | `/{uuid}` | none | Delete a course |

No endpoint applies `require_authenticated_user` or `require_permission`.

**Cross-module dependencies**: `course_category` — `ICourseCategoryRepository`/`SQLAlchemyCourseCategoryRepository` are used to validate `category_ids` on create/update and to resolve `category_names` for responses.

## Events

This module defines no domain events (`domain/events.py` does not exist) and publishes nothing. It has no `infrastructure/event_handlers.py` and subscribes to nothing.
