class NotificationNotFoundError(Exception):
    """Raised when a notification cannot be found by uuid."""


class NotNotificationRecipientError(Exception):
    """Raised when acting on someone else's notification."""
