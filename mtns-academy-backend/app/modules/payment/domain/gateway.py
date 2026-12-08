"""The payment gateway port.

**The load-bearing rule of this module: a callback payload is never the source
of truth.** ``parse_callback`` only extracts identifiers and checks whatever
signature the provider offers; the state transition is then driven by
``verify``, a server-to-server call the caller cannot forge.

This is not defensiveness for its own sake. bKash's callback is a browser
redirect carrying a payment id and no signature at all — anyone can construct
one. Making verification unconditional means no adapter can be the weak link.
"""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from app.core.money import Currency
from app.modules.payment.domain.entities import PaymentProvider

JsonDict = dict[str, object]


@dataclass(frozen=True)
class PaymentInitiation:
    """What the caller wants to charge."""

    merchant_ref: str
    amount: Decimal
    currency: Currency
    customer_email: str
    customer_name: str
    customer_phone: str | None = None
    description: str = ""


@dataclass(frozen=True)
class PaymentInitiationResult:
    """Where to send the customer, and what the gateway called this attempt."""

    redirect_url: str
    gateway_transaction_id: str | None = None
    gateway_status: str | None = None
    raw: JsonDict = field(default_factory=dict)


@dataclass(frozen=True)
class GatewayVerification:
    """The gateway's own account of a payment, fetched server to server."""

    merchant_ref: str
    succeeded: bool
    amount: Decimal
    currency: Currency
    gateway_transaction_id: str | None = None
    gateway_status: str | None = None
    failure_code: str | None = None
    failure_reason: str | None = None
    raw: JsonDict = field(default_factory=dict)


@dataclass(frozen=True)
class GatewayCallback:
    """Identifiers lifted from an inbound callback or webhook.

    ``signature_valid`` records whether the provider's own integrity check
    passed. It is stored for audit; it is never sufficient on its own to move a
    payment, because several providers offer no signature.
    """

    merchant_ref: str
    provider_event_id: str | None
    event_type: str
    signature_valid: bool
    gateway_transaction_id: str | None = None
    raw: JsonDict = field(default_factory=dict)


@dataclass(frozen=True)
class GatewayRefund:
    succeeded: bool
    gateway_refund_id: str | None = None
    raw: JsonDict = field(default_factory=dict)


class IPaymentGateway(ABC):
    provider: PaymentProvider

    @abstractmethod
    async def initiate(self, request: PaymentInitiation) -> PaymentInitiationResult:
        """Open a payment with the provider and return where to send the customer."""

    @abstractmethod
    async def verify(self, merchant_ref: str, gateway_transaction_id: str | None) -> GatewayVerification:
        """Ask the provider what actually happened. The only trusted answer."""

    @abstractmethod
    def parse_callback(self, headers: Mapping[str, str], raw_body: bytes) -> GatewayCallback:
        """Extract identifiers from an inbound callback. Does not decide anything."""

    @abstractmethod
    async def refund(self, gateway_transaction_id: str, amount: Decimal, reason: str) -> GatewayRefund:
        """Return money to the customer."""
