# Course Category Module

## Business Logic

A simple taxonomy module: named categories (e.g. "Web Development", "Data Science") that courses are tagged with. Consumed by the `course` module to validate and label a course's `category_ids`.

- **Name uniqueness**: creating or renaming a category to a name already in use raises `CourseCategoryAlreadyExistsError`.
- No status/lifecycle beyond existing — categories are either present or deleted (hard delete via the repository; no soft-delete/archival state).
- Entity mutation is done through explicit behavior methods (`update_name`, `update_description`) even though the use case currently applies them via simple field assignment in practice — see `use_cases/update_category.py`.

## Technical Documentation

`api/router.py` -> use case (`use_cases/*.py`) -> `CourseCategory` domain entity / `ICourseCategoryRepository` -> `SQLAlchemyCourseCategoryRepository`. This is the simplest module in the codebase: CRUD + list, no cross-module reads, no events. Domain exceptions map to `AppException` via the router's `DOMAIN_TO_APP` table.

**Key domain objects**
- `CourseCategory` (entity): `name`, `description`. Behavior: `update_name()`, `update_description()`.
- `domain/exceptions.py`: `CourseCategoryNotFoundError`, `CourseCategoryAlreadyExistsError`.

**API endpoints** (prefix `/course-categories`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `` | none | Create a category |
| GET | `` | none | List categories (paginated) |
| GET | `/{uuid}` | none | Get a category by UUID |
| PATCH | `/{uuid}` | none | Update a category's name/description |
| DELETE | `/{uuid}` | none | Delete a category |

No endpoint applies `require_authenticated_user` or `require_permission`.

**Cross-module dependencies**: none. This module has zero imports from other `app.modules.*` packages; it is depended *on* by `course`, not the other way around.

## Events

This module defines no domain events (no `domain/events.py`) and publishes nothing. It has no `infrastructure/event_handlers.py` and subscribes to nothing.
