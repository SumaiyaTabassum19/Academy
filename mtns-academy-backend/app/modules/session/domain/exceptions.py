class SessionNotFoundError(Exception):
    """Raised when a session cannot be found by uuid."""


class NotSessionOwnerError(Exception):
    """Raised when the caller does not own the session they are acting on."""


class SessionAlreadyRevokedError(Exception):
    """Raised when revoking a session that is already revoked."""
