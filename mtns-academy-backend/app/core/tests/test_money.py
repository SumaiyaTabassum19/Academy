from decimal import Decimal

import pytest

from app.core.money import Currency, Money, quantize


def test_money_quantises_to_two_places() -> None:
    assert Money(Decimal("10.005")).amount == Decimal("10.01")
    assert Money(Decimal("10")).amount == Decimal("10.00")


def test_rounding_is_half_up_not_bankers() -> None:
    """Python's default ROUND_HALF_EVEN would give 0.12 and surprise an accountant."""
    assert quantize(Decimal("0.125")) == Decimal("0.13")
    assert quantize(Decimal("0.135")) == Decimal("0.14")


def test_floats_are_refused() -> None:
    """Decimal(0.1) is 0.1000000000000000055…; accepting it seeds rounding errors."""
    with pytest.raises(TypeError):
        Money.of(0.1)  # type: ignore[arg-type]


def test_money_accepts_str_and_int() -> None:
    assert Money.of("19.99").amount == Decimal("19.99")
    assert Money.of(20).amount == Decimal("20.00")


def test_negative_money_is_rejected() -> None:
    with pytest.raises(ValueError):
        Money(Decimal("-1"))


def test_addition_and_subtraction() -> None:
    assert (Money(Decimal("10.50")) + Money(Decimal("4.50"))).amount == Decimal("15.00")
    assert (Money(Decimal("10.50")) - Money(Decimal("0.50"))).amount == Decimal("10.00")


def test_currencies_cannot_be_mixed() -> None:
    with pytest.raises(ValueError):
        Money(Decimal("1"), Currency.BDT) + Money(Decimal("1"), Currency.USD)


def test_percent() -> None:
    assert Money(Decimal("1000")).percent(Decimal("15")).amount == Decimal("150.00")
    assert Money(Decimal("999.99")).percent(Decimal("7.5")).amount == Decimal("75.00")


def test_repeated_addition_does_not_drift() -> None:
    """The float equivalent of this loop lands on 0.9999999999999999."""
    total = Money(Decimal("0"))
    for _ in range(10):
        total = total + Money(Decimal("0.10"))
    assert total.amount == Decimal("1.00")
