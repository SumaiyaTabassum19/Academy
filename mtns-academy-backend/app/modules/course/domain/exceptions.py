class CourseNotFoundError(Exception):
    pass


class CourseAlreadyExistsError(Exception):
    pass


class InvalidCourseCategoryError(Exception):
    pass


class InvalidCourseStatusTransitionError(Exception):
    pass


class InvalidCoursePriceError(Exception):
    """Raised when a submitted price violates a pricing rule."""


class CoursePriceNotFoundError(Exception):
    """Raised when a course has no active price."""

class InvalidCourseAssignmentError(Exception):
    """Raised when course instructor or TA assignments are invalid."""