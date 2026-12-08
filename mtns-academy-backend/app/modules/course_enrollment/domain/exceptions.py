class CourseEnrollmentNotFoundError(Exception):
    pass


class CourseEnrollmentAlreadyExistsError(Exception):
    pass


class EnrollmentCourseNotFoundError(Exception):
    pass


class EnrollmentStudentNotFoundError(Exception):
    pass


class InvalidEnrollmentStatusTransitionError(Exception):
    pass


class LessonAccessDeniedError(Exception):
    """Raised when a learner is not entitled to a course's lesson video."""


class LessonNotFoundError(Exception):
    """Raised when a lesson key does not address a lesson in the course."""


class InvalidCourseAssignmentError(Exception):
    """Raised when course instructor or TA assignments are invalid."""
