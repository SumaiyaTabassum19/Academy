"""A gateway that behaves like a real one without leaving the process.

Written before any real adapter so the whole payment path — initiation,
callback, verification, activation, refund — could be built and tested with no
merchant account and no network. Every use-case test runs against this.

It signs its own callbacks with HMAC over the app's JWT secret, so the
signature-checking branch is genuinely exercised rather than stubbed to True.

**Never registered when ENVIRONMENT is production**; there is a test asserting
that, because a fake gateway reachable in production would mint free
enrollments.
"""

import hashlib
import hmac
import json
from collections.abc import Mapping
from decimal import Decimal

from app.core.money import Currency
from app.core.settings import settings
from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.domain.gateway import (
    GatewayCallback,
    GatewayRefund,
    GatewayVerification,
    IPaymentGateway,
    PaymentInitiation,
    PaymentInitiationResult,
)

SIGNATURE_HEADER = "x-fake-signature"


def sign(body: bytes) -> str:
    return hmac.new(settings.JWT_SECRET_KEY.encode(), body, hashlib.sha256).hexdigest()


def _opt_str(payload: Mapping[str, object], key: str) -> str | None:
    """A present, non-empty value as str; otherwise None."""
    value = payload.get(key)
    return str(value) if value not in (None, "") else None


class FakePaymentGateway(IPaymentGateway):
    provider = PaymentProvider.FAKE

    def __init__(self) -> None:
        # What `verify` will report, keyed by merchant_ref. The local checkout
        # page writes here when someone clicks succeed or fail.
        self.outcomes: dict[str, bool] = {}
        self.cancelled: set[str] = set()
        self.refunds: dict[str, Decimal] = {}
        self._amounts: dict[str, tuple[Decimal, Currency]] = {}

    async def initiate(self, request: PaymentInitiation) -> PaymentInitiationResult:
        self._amounts[request.merchant_ref] = (request.amount, request.currency)
        return PaymentInitiationResult(
            #redirect_url=f"/api/v1/public/payments/fake/checkout/{request.merchant_ref}",
            redirect_url=(
                f"http://localhost:8000/api/v1/public/payments/fake/checkout/"
                f"{request.merchant_ref}"
                ),
            gateway_transaction_id=f"FAKE-{request.merchant_ref}",
            gateway_status="initiated",
            raw={"provider": "fake", "merchant_ref": request.merchant_ref},
        )

    def expect(self, merchant_ref: str, amount: Decimal, currency: Currency = Currency.BDT) -> None:
        """Register what this reference is worth, without going through initiate."""
        self._amounts[merchant_ref] = (amount, currency)

    def settle(
        self, merchant_ref: str, *, succeeded: bool, cancelled: bool = False
    ) -> None:
        """Record success, failure, or cancellation from local checkout."""
        if cancelled:
            self.cancelled.add(merchant_ref)
            self.outcomes[merchant_ref] = False
        else:
            self.cancelled.discard(merchant_ref)
            self.outcomes[merchant_ref] = succeeded

    async def verify(self, merchant_ref: str, gateway_transaction_id: str | None) -> GatewayVerification:
        amount, currency = self._amounts.get(merchant_ref, (Decimal("0.00"), Currency.BDT))
        cancelled = merchant_ref in self.cancelled
        succeeded = self.outcomes.get(merchant_ref, False)
        return GatewayVerification(
            merchant_ref=merchant_ref,
            succeeded=succeeded,
            amount=amount,
            currency=currency,
            gateway_transaction_id=gateway_transaction_id or f"FAKE-{merchant_ref}",
            gateway_status="CANCELLED" if cancelled else ("VALID" if succeeded else "FAILED"),
            failure_code="FAKE_CANCELLED" if cancelled else (None if succeeded else "FAKE_DECLINED"),
            failure_reason=(
                "Customer cancelled the fake checkout."
                if cancelled
                else (None if succeeded else "Declined on the fake checkout page.")
            ),
            raw={
                "provider": "fake",
                "succeeded": succeeded,
                "cancelled": cancelled,
            },
        )

    def parse_callback(self, headers: Mapping[str, str], raw_body: bytes) -> GatewayCallback:
        payload = json.loads(raw_body or b"{}")
        supplied = headers.get(SIGNATURE_HEADER, "")
        # compare_digest, not ==, so a wrong signature cannot be discovered a
        # byte at a time by timing the comparison.
        valid = hmac.compare_digest(supplied, sign(raw_body))

        return GatewayCallback(
            merchant_ref=str(payload.get("merchant_ref", "")),
            provider_event_id=_opt_str(payload, "event_id"),
            event_type=str(payload.get("event_type", "payment.updated")),
            signature_valid=valid,
            gateway_transaction_id=_opt_str(payload, "gateway_transaction_id"),
            raw=payload,
        )

    async def refund(self, gateway_transaction_id: str, amount: Decimal, reason: str) -> GatewayRefund:
        self.refunds[gateway_transaction_id] = self.refunds.get(gateway_transaction_id, Decimal("0")) + amount
        return GatewayRefund(
            succeeded=True,
            gateway_refund_id=f"FAKE-REFUND-{gateway_transaction_id}",
            raw={"provider": "fake", "amount": str(amount), "reason": reason},
        )
