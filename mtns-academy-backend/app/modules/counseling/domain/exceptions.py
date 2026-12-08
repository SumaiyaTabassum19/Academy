class SlotNotFoundError(Exception):
    """Raised when a counseling slot cannot be found by id or uuid."""


class BookingNotFoundError(Exception):
    """Raised when a counseling booking cannot be found by id or uuid."""


class SlotNotAvailableError(Exception):
    """Raised when a slot is not open (or already has an active booking)."""


class SelfBookingNotAllowedError(Exception):
    """Raised when the slot's own instructor attempts to book it."""


class InvalidSlotTimeError(Exception):
    """Raised when a slot's start/end time is invalid or in the past."""


class SlotOverlapError(Exception):
    """Raised when a new slot overlaps with an existing non-cancelled slot for the instructor."""


class InvalidSlotStatusTransitionError(Exception):
    """Raised when a slot status transition is not permitted from its current status."""


class InvalidBookingStatusTransitionError(Exception):
    """Raised when a booking status transition is not permitted from its current status."""


class NotSlotOwnerError(Exception):
    """Raised when the caller is not the owning instructor (or a superuser) of a slot."""


class NotBookingOwnerError(Exception):
    """Raised when the caller is not the owning student of a booking."""
