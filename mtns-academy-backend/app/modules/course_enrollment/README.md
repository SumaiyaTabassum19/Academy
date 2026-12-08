# Course Enrollment Module

## Business Logic

Models a student's enrollment in a course — the join between `user` (as student) and `course`, plus payment/status tracking.

- **Enrolling** validates that both the course and the student exist (`EnrollmentCourseNotFoundError`, `EnrollmentStudentNotFoundError`) and that the student isn't already enrolled in that course (`CourseEnrollmentAlreadyExistsError` — one active/any enrollment per course+student pair, looked up via `get_by_course_and_student`).
- **Enrollment status** lifecycle: `pending` -> `active` -> `completed`, or `-> cancelled` from any state. `cancel()` is the one transition with an explicit guard: cancelling an already-cancelled enrollment raises `InvalidEnrollmentStatusTransitionError` — it is not idempotent.
- **Payment status** (`pending` -> `paid` / `failed` / `refunded`) and **payment type** (`free`, `paid`, `partial`) are tracked independently of enrollment status — nothing in the domain enforces that payment must be `paid` before enrollment can become `active`; the generic `PATCH` endpoint allows any combination to be set directly.
- New enrollments default to `payment_type="paid"` unless the request specifies otherwise, and start in `PENDING`/`PENDING` (enrollment/payment) status.
- Deletion is not exposed — there is no delete endpoint/use case, only `cancel`.

## Technical Documentation

`api/router.py` builds CQRS commands/queries and delegates to `use_cases/`, which validate against `ICourseRepository` and `IUserRepository` (for enrollment creation) and `ICourseEnrollmentRepository`, mutate the `CourseEnrollment` entity via its behavior methods (`activate`, `complete`, `cancel`, `mark_paid`, `mark_refunded`), and persist through `SQLAlchemyCourseEnrollmentRepository`. This module has no `domain/events.py` and publishes nothing.

**Key domain objects**
- `CourseEnrollment` (entity): `course_id`, `student_id`, `enrollment_status`, `payment_status`, `payment_type`, `promo_used`. Behavior: `activate()`, `complete()`, `cancel()` (raises on double-cancel), `mark_paid()`, `mark_refunded()`.
- `EnrollmentStatus` (enum): `pending`, `active`, `completed`, `cancelled`.
- `PaymentStatus` (enum): `pending`, `paid`, `failed`, `refunded`.
- `PaymentType` (enum): `free`, `paid`, `partial`.
- `domain/exceptions.py`: `CourseEnrollmentNotFoundError`, `CourseEnrollmentAlreadyExistsError`, `EnrollmentCourseNotFoundError`, `EnrollmentStudentNotFoundError`, `InvalidEnrollmentStatusTransitionError`.

**API endpoints** (prefix `/enrollments`)

| Method | Path | Auth guard | Purpose |
|---|---|---|---|
| POST | `` | none | Enroll a student in a course |
| GET | `` | none | List enrollments (filter by course/student/status, paginated) |
| GET | `/{uuid}` | none | Get an enrollment by UUID |
| PATCH | `/{uuid}` | none | Update enrollment/payment status or payment type |
| POST | `/{uuid}/cancel` | none | Cancel an enrollment |

No endpoint applies `require_authenticated_user` or `require_permission`.

**Cross-module dependencies**: `course` (`ICourseRepository`/`SQLAlchemyCourseRepository` — validates the course exists when enrolling); `user` (`IUserRepository`/`SQLAlchemyUserRepository` — validates the student exists when enrolling).

## Events

This module defines no domain events (no `domain/events.py`) and publishes nothing. It has no `infrastructure/event_handlers.py` and subscribes to nothing.
