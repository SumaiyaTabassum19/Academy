"""SSLCommerz adapter.

Chosen as the first real provider because it is an aggregator: one merchant
onboarding covers cards, bKash, Nagad and Rocket, collapsing four approval
tracks into one, and its sandbox is self-service.

The IPN carries a `verify_sign` MD5, which this checks â€” but that check is never
what decides the outcome. `verify` calls the Validation API and compares the
amount, currency and merchant reference before anything is believed.
"""

import hashlib
import json
import logging
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qs, urlsplit

import httpx

from app.core.money import Currency
from app.core.settings import settings
from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.domain.exceptions import PaymentAmountMismatchError
from app.modules.payment.domain.gateway import (
    GatewayCallback,
    GatewayRefund,
    GatewayVerification,
    IPaymentGateway,
    PaymentInitiation,
    PaymentInitiationResult,
)

logger = logging.getLogger(__name__)

SANDBOX = "https://sandbox.sslcommerz.com"
LIVE = "https://securepay.sslcommerz.com"

VALID_STATUSES = {"VALID", "VALIDATED"}


def _opt_str(payload: Mapping[str, object], key: str) -> str | None:
    """A present, non-empty value as str; otherwise None."""
    value = payload.get(key)
    return str(value) if value not in (None, "") else None


class SSLCommerzGateway(IPaymentGateway):
    provider = PaymentProvider.SSLCOMMERZ

    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client
        self._base = SANDBOX if settings.SSLCZ_SANDBOX else LIVE

    async def _post(self, path: str, data: dict[str, object]) -> dict[str, object]:
        if self._client is not None:
            response = await self._client.post(f"{self._base}{path}", data=data)
        else:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(f"{self._base}{path}", data=data)
        response.raise_for_status()
        return dict(response.json())

    async def _get(self, path: str, params: dict[str, str]) -> dict[str, object]:
        if self._client is not None:
            response = await self._client.get(f"{self._base}{path}", params=params)
        else:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(f"{self._base}{path}", params=params)
        response.raise_for_status()
        return dict(response.json())

    async def initiate(self, request: PaymentInitiation) -> PaymentInitiationResult:
        payload: dict[str, object] = {
            "store_id": settings.SSLCZ_STORE_ID,
            "store_passwd": settings.SSLCZ_STORE_PASSWORD,
            "total_amount": str(request.amount),
            "currency": request.currency.value,
            "tran_id": request.merchant_ref,
            "success_url": settings.PAYMENT_SUCCESS_URL,
            "fail_url": settings.PAYMENT_FAIL_URL,
            "cancel_url": settings.PAYMENT_CANCEL_URL,
            "ipn_url": settings.PAYMENT_IPN_URL,
            "cus_name": request.customer_name,
            "cus_email": request.customer_email,
            "cus_phone": request.customer_phone or "N/A",
            "product_name": request.description or "Course enrolment",
            "product_category": "education",
            "product_profile": "non-physical-goods",
            "shipping_method": "NO",
        }
        body = await self._post("/gwprocess/v4/api.php", payload)

        if str(body.get("status")) not in {"SUCCESS", "SUCCESSFUL"}:
            raise RuntimeError(f"SSLCommerz refused the session: {body.get('failedreason') or body}")

        redirect_url = _opt_str(body, "GatewayPageURL")
        if not redirect_url:
            raise RuntimeError(
                "SSLCommerz did not return a checkout URL."
            )

        diagnostics: dict[str, object] = {
            "scheme": None,
            "hostname": None,
            "port": None,
            "path": None,
            "expected_host": urlsplit(self._base).hostname,
        }

        try:
            parsed_url = urlsplit(redirect_url)
            expected_host = urlsplit(self._base).hostname

            diagnostics.update({
                "scheme": parsed_url.scheme,
                "hostname": parsed_url.hostname,
                "port": parsed_url.port,
                "path": parsed_url.path,
                "expected_host": expected_host,
            })

            valid_url = (
                parsed_url.scheme == "https"
                and parsed_url.hostname is not None
                and parsed_url.hostname.lower() == expected_host
                and parsed_url.username is None
                and parsed_url.password is None
                and parsed_url.port in (None, 443)
                and (
                parsed_url.path.startswith("/gwprocess/")
                or parsed_url.path.startswith("/EasyCheckOut/")
            )
            )
        except ValueError:
            valid_url = False

        if not valid_url:
            logger.error(
                "SSLCommerz checkout URL validation failed: %s",
                diagnostics,
            )
            raise RuntimeError(
                "SSLCommerz returned an untrusted checkout URL."
            )

        return PaymentInitiationResult(
            redirect_url=redirect_url,
            gateway_transaction_id=_opt_str(body, "sessionkey"),
            gateway_status=str(body.get("status")),
            raw=body,
        )

    async def verify(self, merchant_ref: str, gateway_transaction_id: str | None) -> GatewayVerification:
        """Ask SSLCommerz what happened. This is the only trusted account."""
        body = await self._get(
            "/validator/api/merchantTransIDvalidationAPI.php",
            {
                "tran_id": merchant_ref,
                "store_id": str(settings.SSLCZ_STORE_ID),
                "store_passwd": str(settings.SSLCZ_STORE_PASSWORD),
                "format": "json",
            },
        )

        elements = body.get("element") or []
        record: dict[str, object] = elements[0] if isinstance(elements, list) and elements else body

        status = str(record.get("status", ""))
        returned_ref = _opt_str(record, "tran_id")

        if not returned_ref:
            raise PaymentAmountMismatchError(
                "SSLCommerz validation response is missing the merchant reference."
            )

        raw_amount = record.get("currency_amount") or record.get("amount") or "0"
        raw_currency = (
            _opt_str(record, "currency_type")
            or _opt_str(record, "currency")
        )

        if status in VALID_STATUSES:
            if raw_currency not in {currency.value for currency in Currency}:
                raise PaymentAmountMismatchError(
                    "SSLCommerz validation response has a missing or unsupported currency."
                )

            try:
                verified_amount = Decimal(str(raw_amount))
            except (InvalidOperation, ValueError):
                raise PaymentAmountMismatchError(
                    "SSLCommerz validation response has an invalid amount."
                ) from None

            verified_currency = Currency(raw_currency)
        else:
            verified_amount = Decimal(str(raw_amount))
            verified_currency = (
                Currency(raw_currency)
                if raw_currency in {currency.value for currency in Currency}
                else Currency.BDT
            )

        return GatewayVerification(
            merchant_ref=returned_ref,
            succeeded=status in VALID_STATUSES,
            amount=verified_amount,
            currency=verified_currency,
            gateway_transaction_id=_opt_str(record, "bank_tran_id"),
            gateway_status=status,
            failure_code=None if status in VALID_STATUSES else status or "UNKNOWN",
            failure_reason=None if status in VALID_STATUSES else str(record.get("error", "")) or None,
            raw=record,
        )

    def parse_callback(self, headers: Mapping[str, str], raw_body: bytes) -> GatewayCallback:
        """Lift identifiers from an IPN. Decides nothing on its own."""
        payload = self._decode(raw_body)

        return GatewayCallback(
            merchant_ref=str(payload.get("tran_id", "")),
            # SSLCommerz has no event id, so the validation id serves as the
            # dedupe key â€” it is unique per settled transaction.
            provider_event_id=_opt_str(payload, "val_id"),
            event_type=str(payload.get("status", "IPN")),
            signature_valid=self._verify_signature(payload),
            gateway_transaction_id=_opt_str(payload, "bank_tran_id"),
            raw=payload,
        )

    @staticmethod
    def _decode(raw_body: bytes) -> dict[str, object]:
        """IPNs arrive form-encoded; sandbox tooling sometimes sends JSON."""
        text = raw_body.decode("utf-8", errors="replace")
        if text.lstrip().startswith("{"):
            try:
                return dict(json.loads(text))
            except json.JSONDecodeError:
                return {}
        return {k: v[0] for k, v in parse_qs(text).items()}

    @staticmethod
    def _verify_signature(payload: dict[str, object]) -> bool:
        """Check SSLCommerz's verify_sign MD5.

        Recorded for audit only. A payment is never moved on the strength of
        this alone â€” ``verify`` is what decides.
        """
        supplied = str(payload.get("verify_sign", ""))
        keys = str(payload.get("verify_key", ""))
        if not supplied or not keys:
            return False

        try:
            store_hash = hashlib.md5(str(settings.SSLCZ_STORE_PASSWORD).encode()).hexdigest()
            parts = [f"{key}={payload.get(key, '')}" for key in sorted(keys.split(","))]
            parts.append(f"store_passwd={store_hash}")
            expected = hashlib.md5("&".join(sorted(parts)).encode()).hexdigest()
            return hashlib.sha256(expected.encode()).digest() == hashlib.sha256(supplied.encode()).digest()
        except Exception:
            logger.warning("Could not verify an SSLCommerz IPN signature", exc_info=True)
            return False

    async def refund(self, gateway_transaction_id: str, amount: Decimal, reason: str) -> GatewayRefund:
        body = await self._get(
            "/validator/api/merchantTransIDvalidationAPI.php",
            {
                "bank_tran_id": gateway_transaction_id,
                "store_id": str(settings.SSLCZ_STORE_ID),
                "store_passwd": str(settings.SSLCZ_STORE_PASSWORD),
                "refund_amount": str(amount),
                "refund_remarks": reason,
                "format": "json",
            },
        )
        status = str(body.get("APIConnect", "")) or str(body.get("status", ""))
        return GatewayRefund(
            succeeded=status in {"DONE", "SUCCESS", "success"},
            gateway_refund_id=_opt_str(body, "refund_ref_id"),
            raw=body,
        )



