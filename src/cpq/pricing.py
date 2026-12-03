"""Price waterfall: list -> volume tier -> discount, every step recorded for each line."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from cpq.catalog import Catalog
from cpq.configure import Configuration

CENT = Decimal("0.01")


def cents(d: Decimal) -> Decimal:
    return d.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Step:
    name: str
    unit_price: Decimal


@dataclass(frozen=True)
class PricedLine:
    product: str
    quantity: int
    steps: tuple[Step, ...]

    @property
    def net_unit_price(self) -> Decimal:
        return self.steps[-1].unit_price

    @property
    def total(self) -> Decimal:
        return cents(self.net_unit_price * self.quantity)


@dataclass(frozen=True)
class Quote:
    lines: tuple[PricedLine, ...]

    @property
    def total(self) -> Decimal:
        return sum((l.total for l in self.lines), Decimal("0.00"))

    @property
    def list_total(self) -> Decimal:
        return sum((cents(l.steps[0].unit_price * l.quantity) for l in self.lines), Decimal("0.00"))


def price(catalog: Catalog, config: Configuration, discount_pct: dict[str, Decimal] | None = None) -> Quote:
    discount_pct = discount_pct or {}
    lines = []
    for code in sorted(config):
        qty = config[code]
        if qty <= 0:
            continue
        p = catalog.product(code)
        steps = [Step("list", cents(p.list_price))]
        tier = cents(p.unit_price(qty))
        if tier != steps[-1].unit_price:
            steps.append(Step("volume tier", tier))
        pct = discount_pct.get(code, Decimal("0"))
        if not Decimal("0") <= pct <= Decimal("100"):
            raise ValueError(f"discount for {code} must be between 0 and 100")
        if pct:
            steps.append(Step(f"discount {pct}%", cents(steps[-1].unit_price * (1 - pct / 100))))
        lines.append(PricedLine(code, qty, tuple(steps)))
    return Quote(tuple(lines))
