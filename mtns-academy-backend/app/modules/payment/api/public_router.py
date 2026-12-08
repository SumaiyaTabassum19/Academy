
"""Unauthenticated payment endpoints.

Gateway callbacks are never trusted as proof of payment. Every payment
settlement is verified against the gateway's server-side validation API.

Webhook requests are acknowledged with HTTP 200 for unknown references,
amount mismatches, and duplicate events to prevent unnecessary retries.
"""

import logging
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.core.exceptions import AppException
from app.core.ratelimit import rate_limit
from app.core.response import CleanRoute, SuccessEnvelope
from app.core.settings import settings
from app.modules.payment.api.dependencies import (
    build_confirm_use_case,
    get_enrollment_repo,
    get_counseling_booking_repo,
    get_it_service_payment_repo,
    get_rd_service_payment_repo,
    get_guest_course_order_repo,
    get_event_bus,
    get_payment_event_repo,
    get_payment_repo,
)
from app.modules.payment.api.schemas import WebhookAckResponse
from app.modules.payment.domain.entities import (
    PaymentEventSource,
    PaymentProvider,
    PaymentStatus,
)
from app.modules.payment.domain.exceptions import (
    PaymentAmountMismatchError,
    PaymentNotFoundError,
    UnknownPaymentProviderError,
)
from app.modules.payment.infrastructure.gateways.registry import (
    fake_gateway,
    get_gateway,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/public/payments",
    tags=["payments-public"],
    route_class=CleanRoute,
)


@router.post(
    "/webhook/{provider}",
    dependencies=[Depends(rate_limit(120, 60, scope="payment_webhook"))],
    response_model=SuccessEnvelope[WebhookAckResponse],
    summary="Gateway webhook / IPN",
)
async def payment_webhook(
    provider: str,
    request: Request,
    payment_repo=Depends(get_payment_repo),
    event_repo=Depends(get_payment_event_repo),
    enrollment_repo=Depends(get_enrollment_repo),
    counseling_booking_repo=Depends(get_counseling_booking_repo),
        it_service_repo=Depends(get_it_service_payment_repo),
        rd_service_repo=Depends(get_rd_service_payment_repo),
    event_bus=Depends(get_event_bus),
):
    """Receive a gateway notification and verify it server-to-server."""

    try:
        payment_provider = PaymentProvider(provider)
        gateway = get_gateway(payment_provider)
    except (ValueError, UnknownPaymentProviderError) as exc:
        raise AppException(
            code="UNKNOWN_PAYMENT_PROVIDER",
            status_code=404,
            detail=str(exc),
        ) from exc

    raw_body = await request.body()
    callback = gateway.parse_callback(dict(request.headers), raw_body)

    use_case = build_confirm_use_case(
        payment_repo,
        event_repo,
        enrollment_repo,
        event_bus,
        payment_provider,
        counseling_booking_repo,
            it_service_repo,
            rd_service_repo,
        )

    try:
        result = await use_case.from_callback(
            callback,
            source=PaymentEventSource.WEBHOOK,
        )
    except PaymentNotFoundError:
        await payment_repo.session.rollback()
        logger.warning(
            "Webhook for unknown merchant reference %r",
            callback.merchant_ref,
        )
        return SuccessEnvelope(
            statusCode=200,
            data=WebhookAckResponse(already_processed=True),
        )
    except PaymentAmountMismatchError:
        await payment_repo.session.rollback()
        logger.error(
            "Amount mismatch on webhook for %r",
            callback.merchant_ref,
        )
        return SuccessEnvelope(
            statusCode=200,
            data=WebhookAckResponse(already_processed=True),
        )

    await payment_repo.session.commit()

    return SuccessEnvelope(
        statusCode=200,
        data=WebhookAckResponse(
            already_processed=result.already_processed,
        ),
    )


@router.post(
    "/callback/{provider}/{outcome}",
    response_class=RedirectResponse,
    summary="Browser redirect back from a gateway (POST)",
    operation_id="payment_browser_callback_post",
)
@router.get(
    "/callback/{provider}/{outcome}",
    response_class=RedirectResponse,
    summary="Browser redirect back from a gateway (GET)",
    operation_id="payment_browser_callback_get",
)
async def payment_callback(
    provider: str,
    outcome: str,
    request: Request,
    payment_repo=Depends(get_payment_repo),
    event_repo=Depends(get_payment_event_repo),
    enrollment_repo=Depends(get_enrollment_repo),
    counseling_booking_repo=Depends(get_counseling_booking_repo),
        it_service_repo=Depends(get_it_service_payment_repo),
        rd_service_repo=Depends(get_rd_service_payment_repo),
    guest_course_order_repo=Depends(get_guest_course_order_repo),
    event_bus=Depends(get_event_bus),
):
    """Verify the transaction and redirect the customer to the frontend.

    The outcome in the URL is not trusted. The verified payment status
    determines the final frontend page.
    """

    frontend = settings.PAYMENT_FRONTEND_URL.rstrip("/")

    def redirect_to(
        result: str,
        *,
        is_it_service: bool = False,
        is_rd_service: bool = False,
        guest_order_uuid: str | None = None,
    ) -> RedirectResponse:
        if guest_order_uuid is not None:
            public_web = settings.PUBLIC_WEB_URL.rstrip("/")
            target = (
                f"{public_web}/enrol/complete?"
                f"order={guest_order_uuid}&payment_result={result}"
            )
        elif is_it_service:
            public_web = settings.PUBLIC_WEB_URL.rstrip("/")
            target = f"{public_web}/it-services/track?payment_result={result}"
        elif is_rd_service:
            public_web = settings.PUBLIC_WEB_URL.rstrip("/")
            target = f"{public_web}/rd-services/track?payment_result={result}"
        else:
            target = f"{frontend}/payments/{result}"

        return RedirectResponse(url=target, status_code=303)

    # Accept only the expected callback paths.
    if outcome not in {"success", "failed", "fail", "cancelled", "cancel"}:
        return redirect_to("failed")

    try:
        payment_provider = PaymentProvider(provider)
        gateway = get_gateway(payment_provider)
    except (ValueError, UnknownPaymentProviderError) as exc:
        raise AppException(
            code="UNKNOWN_PAYMENT_PROVIDER",
            status_code=404,
            detail=str(exc),
        ) from exc

    # Browser callbacks may contain query parameters or a POST body.
    if request.method == "GET":
        raw_body = urlencode(dict(request.query_params)).encode()
    else:
        raw_body = await request.body()

    try:
        callback = gateway.parse_callback(
            dict(request.headers),
            raw_body,
        )
    except Exception:
        logger.exception("Could not parse payment browser callback")
        return redirect_to("failed")

    merchant_ref = (
        callback.merchant_ref
        or request.query_params.get("merchant_ref")
        or request.query_params.get("tran_id")
    )

    if not merchant_ref:
        logger.warning("Payment callback has no merchant reference")
        return redirect_to("failed")

    payment = await payment_repo.get_by_merchant_ref(merchant_ref)

    if payment is None:
        logger.warning(
            "Browser callback for unknown merchant reference %r",
            merchant_ref,
        )
        return redirect_to("failed")

    guest_order_uuid = None
    if payment.guest_course_order_id is not None:
        guest_order = await guest_course_order_repo.get_by_id(
            payment.guest_course_order_id
        )
        if guest_order is not None:
            guest_order_uuid = str(guest_order.uuid)

    use_case = build_confirm_use_case(
        payment_repo,
        event_repo,
        enrollment_repo,
        event_bus,
        payment_provider,
        counseling_booking_repo,
            it_service_repo,
            rd_service_repo,
        )

    try:
        result = await use_case.settle(
            payment.id,
            callback.gateway_transaction_id,
        )
    except PaymentAmountMismatchError:
        await payment_repo.session.rollback()
        logger.exception(
            "Amount mismatch during browser callback for %r",
            merchant_ref,
        )
        return redirect_to(
            "failed",
            is_it_service=payment.it_service_payment_id is not None,
            is_rd_service=payment.rd_service_payment_id is not None,
            guest_order_uuid=guest_order_uuid,
        )
    except PaymentNotFoundError:
        await payment_repo.session.rollback()
        logger.warning(
            "Payment disappeared during callback for %r",
            merchant_ref,
        )
        return redirect_to(
            "failed",
            is_it_service=payment.it_service_payment_id is not None,
            is_rd_service=payment.rd_service_payment_id is not None,
            guest_order_uuid=guest_order_uuid,
        )

    await payment_repo.session.commit()

    # The payment target is read from the persisted payment record.
    # The gateway callback never controls the destination or final status.
    is_it_service = payment.it_service_payment_id is not None
    is_rd_service = payment.rd_service_payment_id is not None
    # Only the verified database status decides the redirect.
    if result.payment.status == PaymentStatus.SUCCEEDED:
        return redirect_to("success", is_it_service=is_it_service, is_rd_service=is_rd_service, guest_order_uuid=guest_order_uuid)

    if result.payment.status == PaymentStatus.CANCELLED:
        return redirect_to("cancelled", is_it_service=is_it_service, is_rd_service=is_rd_service, guest_order_uuid=guest_order_uuid)

    if result.payment.status in {
        PaymentStatus.INITIATED,
        PaymentStatus.PENDING,
    }:
        return redirect_to("pending", is_it_service=is_it_service, is_rd_service=is_rd_service, guest_order_uuid=guest_order_uuid)

    return redirect_to("failed", is_it_service=is_it_service, is_rd_service=is_rd_service, guest_order_uuid=guest_order_uuid)


if settings.ENVIRONMENT != "production":

    @router.get(
        "/fake/checkout/{merchant_ref}",
        response_class=HTMLResponse,
        summary="Fake checkout page (non-production only)",
    )
    async def fake_checkout_page(merchant_ref: str):
        """Display the fake payment checkout page."""

        return HTMLResponse(
            content=f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>MTNS Academy - Fake Payment</title>
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        background: #f4f6fb;
                        display: flex;
                        justify-content: center;
                        align-items: center;
                        min-height: 100vh;
                        margin: 0;
                    }}
                    .card {{
                        background: white;
                        padding: 35px;
                        border-radius: 14px;
                        box-shadow: 0 5px 25px rgba(0,0,0,.08);
                        width: 340px;
                        text-align: center;
                    }}
                    button {{
                        width: 100%;
                        padding: 13px;
                        margin: 8px 0;
                        border: none;
                        border-radius: 7px;
                        color: white;
                        font-size: 15px;
                        cursor: pointer;
                    }}
                    .success {{ background: #198754; }}
                    .failed {{ background: #dc3545; }}
                    .cancel {{ background: #6c757d; }}
                    small {{ color: #777; word-break: break-all; }}
                </style>
            </head>
            <body>
                <div class="card">
                    <h2>MTNS Academy</h2>
                    <h3>Fake Payment Checkout</h3>
                    <p>Choose a payment result for testing.</p>
                    <small>Reference: {merchant_ref}</small>

                    <form method="POST"
                        action="/api/v1/public/payments/fake/checkout/{merchant_ref}?succeeded=true">
                        <button class="success" type="submit">
                            Simulate Successful Payment
                        </button>
                    </form>

                    <form method="POST"
                        action="/api/v1/public/payments/fake/checkout/{merchant_ref}?succeeded=false">
                        <button class="failed" type="submit">
                            Simulate Failed Payment
                        </button>
                    </form>

                    <form method="POST"
                        action="/api/v1/public/payments/fake/checkout/{merchant_ref}?cancelled=true">
                        <button class="cancel" type="submit">
                            Cancel Payment
                        </button>
                    </form>
                </div>
            </body>
            </html>
            """
        )

    @router.post(
        "/fake/checkout/{merchant_ref}",
        response_model=SuccessEnvelope[WebhookAckResponse],
        summary="Fake checkout (non-production only)",
    )
    async def fake_checkout(
        merchant_ref: str,
        succeeded: bool = True,
        cancelled: bool = False,
        payment_repo=Depends(get_payment_repo),
        event_repo=Depends(get_payment_event_repo),
        enrollment_repo=Depends(get_enrollment_repo),
        event_bus=Depends(get_event_bus),
        counseling_booking_repo=Depends(get_counseling_booking_repo),
        it_service_repo=Depends(get_it_service_payment_repo),
        rd_service_repo=Depends(get_rd_service_payment_repo),
    ):
        """Simulate a payment through the fake gateway."""

        gateway = fake_gateway()
        gateway.settle(
            merchant_ref,
            succeeded=succeeded,
            cancelled=cancelled,
        )

        payment = await payment_repo.get_by_merchant_ref(merchant_ref)

        if payment is None:
            raise AppException(
                code="PAYMENT_NOT_FOUND",
                status_code=404,
                detail="Unknown payment reference.",
            )

        use_case = build_confirm_use_case(
            payment_repo,
            event_repo,
            enrollment_repo,
            event_bus,
            PaymentProvider.FAKE,
            counseling_booking_repo,
            it_service_repo,
            rd_service_repo,
        )

        result = await use_case.settle(payment.id)

        return SuccessEnvelope(
            statusCode=200,
            data=WebhookAckResponse(
                already_processed=result.already_processed,
            ),
        )
