import pytest

from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.domain.exceptions import UnknownPaymentProviderError
from app.modules.payment.infrastructure.gateways import registry
from app.modules.payment.infrastructure.gateways.fake import FakePaymentGateway


def test_the_fake_gateway_is_available_outside_production(monkeypatch) -> None:
    monkeypatch.setattr("app.core.settings.settings.ENVIRONMENT", "development")
    assert PaymentProvider.FAKE in registry.available_providers()
    assert isinstance(registry.get_gateway(PaymentProvider.FAKE), FakePaymentGateway)


def test_the_fake_gateway_is_never_available_in_production(monkeypatch) -> None:
    """A fake gateway reachable in production would mint free enrollments."""
    monkeypatch.setattr("app.core.settings.settings.ENVIRONMENT", "production")

    assert PaymentProvider.FAKE not in registry.available_providers()
    with pytest.raises(UnknownPaymentProviderError):
        registry.get_gateway(PaymentProvider.FAKE)


def test_sslcommerz_is_always_available(monkeypatch) -> None:
    monkeypatch.setattr("app.core.settings.settings.ENVIRONMENT", "production")
    assert PaymentProvider.SSLCOMMERZ in registry.available_providers()


def test_an_unimplemented_provider_is_refused(monkeypatch) -> None:
    monkeypatch.setattr("app.core.settings.settings.ENVIRONMENT", "development")
    with pytest.raises(UnknownPaymentProviderError):
        registry.get_gateway(PaymentProvider.BKASH)
