class InstructorProfileNotFoundError(Exception):
    """Raised when an instructor profile cannot be found."""


class InstructorProfileAlreadyExistsError(Exception):
    """Raised when a user already has a profile or a slug is taken."""


class InvalidInstructorProfileError(Exception):
    """Raised when instructor profile data is invalid."""
