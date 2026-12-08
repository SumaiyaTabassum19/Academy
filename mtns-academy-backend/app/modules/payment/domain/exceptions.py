class PaymentNotFoundError(Exception):
    """Raised when a payment cannot be found by uuid or merchant reference."""


class InvalidPaymentStatusTransitionError(Exception):
    """Raised when a payment is moved to a state it cannot reach from its current one."""


class PaymentAmountMismatchError(Exception):
    """Raised when a gateway reports an amount that differs from what we recorded.

    Always fatal for that payment: it means either a tampered callback or a
    genuine gateway discrepancy, and neither should activate an enrollment.
    """


class UnknownPaymentProviderError(Exception):
    """Raised when no adapter is registered for the requested provider."""


class DuplicateWebhookError(Exception):
    """Raised when a gateway event has already been recorded. Not an error condition."""


class RefundExceedsPaymentError(Exception):
    """Raised when refunds would total more than the payment itself."""


class PaymentNotRefundableError(Exception):
    """Raised when refunding a payment that never succeeded."""

class PaymentNotPayableError(Exception):
    """Raised when an enrollment cannot be paid for."""