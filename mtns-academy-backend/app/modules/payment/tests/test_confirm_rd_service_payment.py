from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.core.money import Currency
from app.modules.payment.domain.entities import Payment, PaymentProvider, PaymentStatus
from app.modules.payment.domain.exceptions import PaymentNotFoundError
from app.modules.payment.domain.gateway import GatewayCallback, GatewayVerification
from app.modules.payment.use_cases.confirm_payment import ConfirmPaymentUseCase


AMOUNT = Decimal("2500.00")
MERCHANT_REF = "MTNS-RD-TEST-1"
RD_PAYMENT_ID = 41


class FakeRDServicePaymentRepository:
    def __init__(self, stage, quotation=None, request=None):
        self.stage = stage
        self.quotation = quotation
        self.request = request
        self.updated_payments = []
        self.updated_requests = []
        self.quotation_calls = 0
        self.request_calls = 0

    async def get_payment_by_id(self, payment_id, *, for_update=False):
        assert payment_id == RD_PAYMENT_ID
        assert for_update is True
        return self.stage

    async def update_payment(self, record):
        self.updated_payments.append(record)
        return record

    async def update_request(self, record):
        self.updated_requests.append(record)
        return record

    async def get_quotation_by_id(self, quotation_id, *, for_update=False):
        self.quotation_calls += 1
        return self.quotation

    async def get_request_by_id(self, request_id):
        self.request_calls += 1
        return self.request


async def _run_successful_callback(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    rd_repo,
    monkeypatch,
):
    payment = await payment_repo.create(
        Payment(
            enrollment_id=None,
            user_id=None,
            provider=PaymentProvider.FAKE,
            amount=AMOUNT,
            currency=Currency.BDT,
            idempotency_key="rd-test-idempotency",
            merchant_ref=MERCHANT_REF,
            rd_service_payment_id=RD_PAYMENT_ID,
        )
    )

    async def verify(merchant_ref, gateway_transaction_id):
        return GatewayVerification(
            merchant_ref=merchant_ref,
            succeeded=True,
            amount=AMOUNT,
            currency=Currency.BDT,
            gateway_transaction_id="RD-GATEWAY-TXN-001",
            gateway_status="VALID",
            raw={"status": "VALID"},
        )

    monkeypatch.setattr(gateway, "verify", verify)

    use_case = ConfirmPaymentUseCase(
        payment_repo=payment_repo,
        event_repo=event_repo,
        enrollment_repo=enrollment_repo,
        gateway=gateway,
        event_bus=event_bus,
        rd_service_repo=rd_repo,
    )

    callback = GatewayCallback(
        merchant_ref=MERCHANT_REF,
        provider_event_id="rd-event-001",
        event_type="payment.succeeded",
        signature_valid=True,
        gateway_transaction_id="RD-GATEWAY-TXN-001",
        raw={"merchant_ref": MERCHANT_REF},
    )

    result = await use_case.from_callback(callback)
    return result


@pytest.mark.asyncio
async def test_successful_rd_advance_payment_updates_stage_and_request(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="advance",
        payment_status="initiated",
        paid_at=None,
        provider_transaction_id=None,
    )
    quotation = SimpleNamespace(id=71, request_id=81)
    request = SimpleNamespace(
        id=81,
        status="quoted",
        status_changed_at=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage, quotation, request)

    result = await _run_successful_callback(
        payment_repo,
        event_repo,
        enrollment_repo,
        gateway,
        event_bus,
        rd_repo,
        monkeypatch,
    )

    assert result.payment.status == PaymentStatus.SUCCEEDED
    assert stage.payment_status == "succeeded"
    assert stage.paid_at is not None
    assert stage.provider_transaction_id == "RD-GATEWAY-TXN-001"
    assert len(rd_repo.updated_payments) == 1

    assert request.status == "in_progress"
    assert request.status_changed_at is not None
    assert rd_repo.quotation_calls == 1
    assert rd_repo.request_calls == 1


@pytest.mark.asyncio
async def test_successful_rd_final_payment_does_not_change_request_status(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="final",
        payment_status="initiated",
        paid_at=None,
        provider_transaction_id=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage)

    result = await _run_successful_callback(
        payment_repo,
        event_repo,
        enrollment_repo,
        gateway,
        event_bus,
        rd_repo,
        monkeypatch,
    )

    assert result.payment.status == PaymentStatus.SUCCEEDED
    assert stage.payment_status == "succeeded"
    assert stage.paid_at is not None
    assert stage.provider_transaction_id == "RD-GATEWAY-TXN-001"
    assert len(rd_repo.updated_payments) == 1

    # Final payment must not trigger the advance-payment request transition.
    assert rd_repo.quotation_calls == 0
    assert rd_repo.request_calls == 0


@pytest.mark.asyncio
async def test_rejected_rd_stage_payment_cannot_be_settled(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="advance",
        payment_status="rejected",
        paid_at=None,
        provider_transaction_id=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage)

    with pytest.raises(PaymentNotFoundError, match="cannot be settled"):
        await _run_successful_callback(
            payment_repo,
            event_repo,
            enrollment_repo,
            gateway,
            event_bus,
            rd_repo,
            monkeypatch,
        )

    assert stage.payment_status == "rejected"
    assert stage.paid_at is None
    assert rd_repo.updated_payments == []


async def _build_rd_callback_flow(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    rd_repo,
    monkeypatch,
    verification,
):
    payment = await payment_repo.create(
        Payment(
            enrollment_id=None,
            user_id=None,
            provider=PaymentProvider.FAKE,
            amount=AMOUNT,
            currency=Currency.BDT,
            idempotency_key="rd-lifecycle-test-idempotency",
            merchant_ref=MERCHANT_REF,
            rd_service_payment_id=RD_PAYMENT_ID,
        )
    )

    current = {"verification": verification}

    async def verify(merchant_ref, gateway_transaction_id):
        return current["verification"]

    monkeypatch.setattr(gateway, "verify", verify)

    use_case = ConfirmPaymentUseCase(
        payment_repo=payment_repo,
        event_repo=event_repo,
        enrollment_repo=enrollment_repo,
        gateway=gateway,
        event_bus=event_bus,
        rd_service_repo=rd_repo,
    )

    def callback(event_id):
        return GatewayCallback(
            merchant_ref=MERCHANT_REF,
            provider_event_id=event_id,
            event_type="payment.callback",
            signature_valid=True,
            gateway_transaction_id="RD-GATEWAY-TXN-001",
            raw={"merchant_ref": MERCHANT_REF},
        )

    return payment, use_case, current, callback


def _rd_verification(status):
    succeeded = status == "VALID"
    return GatewayVerification(
        merchant_ref=MERCHANT_REF,
        succeeded=succeeded,
        amount=AMOUNT,
        currency=Currency.BDT,
        gateway_transaction_id="RD-GATEWAY-TXN-001",
        gateway_status=status,
        failure_code=None if succeeded else status,
        failure_reason=None if succeeded else f"Gateway {status.lower()}",
        raw={"status": status},
    )


@pytest.mark.asyncio
async def test_failed_rd_payment_marks_stage_failed(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="advance",
        payment_status="initiated",
        paid_at=None,
        provider_transaction_id=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage)

    payment, use_case, current, callback = await _build_rd_callback_flow(
        payment_repo, event_repo, enrollment_repo, gateway,
        event_bus, rd_repo, monkeypatch, _rd_verification("FAILED"),
    )

    result = await use_case.from_callback(callback("rd-failed-event"))

    assert result.payment.status == PaymentStatus.FAILED
    assert stage.payment_status == "failed"
    assert len(rd_repo.updated_payments) == 1


@pytest.mark.asyncio
async def test_cancelled_rd_payment_marks_stage_failed(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="advance",
        payment_status="initiated",
        paid_at=None,
        provider_transaction_id=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage)

    payment, use_case, current, callback = await _build_rd_callback_flow(
        payment_repo, event_repo, enrollment_repo, gateway,
        event_bus, rd_repo, monkeypatch, _rd_verification("CANCELLED"),
    )

    result = await use_case.from_callback(callback("rd-cancelled-event"))

    assert result.payment.status == PaymentStatus.CANCELLED
    assert stage.payment_status == "failed"
    assert len(rd_repo.updated_payments) == 1


@pytest.mark.asyncio
async def test_duplicate_rd_callback_does_not_settle_twice(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="final",
        payment_status="initiated",
        paid_at=None,
        provider_transaction_id=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage)

    payment, use_case, current, callback = await _build_rd_callback_flow(
        payment_repo, event_repo, enrollment_repo, gateway,
        event_bus, rd_repo, monkeypatch, _rd_verification("VALID"),
    )

    first = await use_case.from_callback(callback("rd-duplicate-event"))
    second = await use_case.from_callback(callback("rd-duplicate-event"))

    assert first.already_processed is False
    assert second.already_processed is True
    assert first.payment.status == PaymentStatus.SUCCEEDED
    assert second.payment.status == PaymentStatus.SUCCEEDED
    assert stage.payment_status == "succeeded"
    assert len(rd_repo.updated_payments) == 1


@pytest.mark.asyncio
async def test_late_failed_rd_callback_cannot_undo_success(
    payment_repo,
    event_repo,
    enrollment_repo,
    gateway,
    event_bus,
    monkeypatch,
):
    stage = SimpleNamespace(
        id=RD_PAYMENT_ID,
        quotation_id=71,
        payment_stage="final",
        payment_status="initiated",
        paid_at=None,
        provider_transaction_id=None,
    )
    rd_repo = FakeRDServicePaymentRepository(stage)

    payment, use_case, current, callback = await _build_rd_callback_flow(
        payment_repo, event_repo, enrollment_repo, gateway,
        event_bus, rd_repo, monkeypatch, _rd_verification("VALID"),
    )

    first = await use_case.from_callback(callback("rd-success-event"))
    current["verification"] = _rd_verification("FAILED")
    late = await use_case.from_callback(callback("rd-late-failed-event"))

    assert first.payment.status == PaymentStatus.SUCCEEDED
    assert late.already_processed is True
    assert late.payment.status == PaymentStatus.SUCCEEDED
    assert stage.payment_status == "succeeded"
    assert len(rd_repo.updated_payments) == 1