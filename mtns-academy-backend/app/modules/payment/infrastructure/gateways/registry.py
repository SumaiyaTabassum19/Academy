"""Resolves a provider name to its adapter.

The fake gateway is registered only outside production. A fake gateway reachable
in production would mint free enrollments, so this is asserted by a test rather
than left to discipline.
"""

from app.core.settings import settings
from app.modules.payment.domain.entities import PaymentProvider
from app.modules.payment.domain.exceptions import UnknownPaymentProviderError
from app.modules.payment.domain.gateway import IPaymentGateway
from app.modules.payment.infrastructure.gateways.fake import FakePaymentGateway
from app.modules.payment.infrastructure.gateways.sslcommerz import SSLCommerzGateway

# Module-level so the fake keeps its recorded outcomes across a request cycle.
_fake = FakePaymentGateway()


def available_providers() -> set[PaymentProvider]:
    providers = {PaymentProvider.SSLCOMMERZ, PaymentProvider.MANUAL}
    if settings.ENVIRONMENT != "production":
        providers.add(PaymentProvider.FAKE)
    return providers


def get_gateway(provider: PaymentProvider) -> IPaymentGateway:
    if provider not in available_providers():
        raise UnknownPaymentProviderError(f"No gateway is registered for '{provider.value}'.")

    if provider is PaymentProvider.FAKE:
        return _fake
    if provider is PaymentProvider.SSLCOMMERZ:
        return SSLCommerzGateway()
    raise UnknownPaymentProviderError(f"Provider '{provider.value}' has no adapter yet.")


def fake_gateway() -> FakePaymentGateway:
    """The shared fake, for the local checkout page and for tests."""
    return _fake
