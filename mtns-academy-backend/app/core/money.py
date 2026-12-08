"""Money arithmetic.

Lives in ``core`` rather than a module so the payment context can use it without
importing ``course``.

Every amount is a ``Decimal`` quantised to two places. Floats are never used:
0.1 + 0.2 != 0.3 in binary floating point, and an invoice that is off by a
hundredth of a taka is a wrong invoice.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

TWO_PLACES = Decimal("0.01")


class Currency(StrEnum):
    BDT = "BDT"
    USD = "USD"


def quantize(amount: Decimal) -> Decimal:
    """Round to 2 decimal places, half away from zero.

    ROUND_HALF_UP matches what an invoice reader expects. Python's default,
    ROUND_HALF_EVEN, would round 0.125 to 0.12 and surprise an accountant.
    """
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def to_decimal(value: object) -> Decimal:
    """Coerce to Decimal without ever passing through float.

    Typed as ``object`` so the float guard is reachable rather than dead code:
    callers do pass floats by accident, and ``Decimal(0.1)`` is
    0.1000000000000000055511151231257827. Silently accepting that is how
    rounding errors enter a ledger.
    """
    if isinstance(value, float):
        raise TypeError("Refusing to build Money from a float; pass a Decimal, int or str.")
    if isinstance(value, Decimal | int | str):
        return Decimal(value)
    raise TypeError(f"Cannot build Money from {type(value).__name__}.")


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: Currency = Currency.BDT

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", quantize(to_decimal(self.amount)))
        if self.amount < 0:
            raise ValueError("Money cannot be negative.")

    @classmethod
    def of(cls, amount: Decimal | int | str, currency: Currency = Currency.BDT) -> Money:
        """Build from a looser literal — useful in tests and config parsing."""
        return cls(to_decimal(amount), currency)

    def __add__(self, other: Money) -> Money:
        self._same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def percent(self, rate: Decimal) -> Money:
        """A percentage of this amount, e.g. ``vat = base.percent(Decimal("15"))``."""
        return Money(self.amount * to_decimal(rate) / Decimal(100), self.currency)

    def is_zero(self) -> bool:
        return self.amount == Decimal("0.00")

    def _same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise ValueError(f"Cannot combine {self.currency} and {other.currency}.")

    def __str__(self) -> str:
        return f"{self.amount} {self.currency.value}"


@dataclass(frozen=True)
class PriceBreakdown:
    """What a student is charged, itemised.

    Produced once at enrolment and frozen onto the enrollment row, so a later
    price change cannot rewrite what someone already paid.
    """

    currency: Currency
    unit_price: Decimal
    discount_amount: Decimal
    vat_amount: Decimal
    tax_amount: Decimal
    service_charge_amount: Decimal
    total_amount: Decimal

    @property
    def is_free(self) -> bool:
        return self.total_amount == Decimal("0.00")
