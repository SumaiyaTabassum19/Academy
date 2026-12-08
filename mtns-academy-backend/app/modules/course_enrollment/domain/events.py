from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentActivatedEvent:
    enrollment_uuid: str
    course_id: int
    student_id: int


@dataclass(frozen=True)
class EnrollmentCancelledEvent:
    enrollment_uuid: str
    course_id: int
    student_id: int


@dataclass(frozen=True)
class EnrollmentCompletedEvent:
    enrollment_uuid: str
    course_id: int
    student_id: int


@dataclass(frozen=True)
class LessonCompletedEvent:
    enrollment_uuid: str
    lesson_key: str
    student_id: int
