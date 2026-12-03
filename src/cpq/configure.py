"""Configuration checking.

Current version checks a finished configuration against each rule directly,
and lists blocked options from DIRECT exclusions only. Known gap: it does not
propagate rules. If A requires B and B excludes C, choosing A should block C,
but this version does not see it (see the xfail test). A propagation engine
with explanations, checked against a brute-force solver, is planned work.
"""

from __future__ import annotations

from dataclasses import dataclass

from cpq.catalog import Catalog, Excludes, MaxQuantity, Requires

Configuration = dict[str, int]  # product code -> quantity (> 0 means selected)


@dataclass(frozen=True)
class Violation:
    rule_id: str
    message: str


def selected(config: Configuration) -> set[str]:
    return {code for code, qty in config.items() if qty > 0}


def check(catalog: Catalog, config: Configuration) -> list[Violation]:
    out: list[Violation] = []
    known = {p.code for p in catalog.products}
    for code, qty in config.items():
        if code not in known:
            out.append(Violation("UNKNOWN_PRODUCT", f"'{code}' is not in the catalogue"))
        elif qty < 0:
            out.append(Violation("NEGATIVE_QUANTITY", f"'{code}' has a negative quantity"))
    chosen = selected(config)
    for r in catalog.rules:
        if isinstance(r, Requires) and r.product in chosen and r.requires not in chosen:
            out.append(Violation(r.id, f"{r.product} requires {r.requires}"))
        elif isinstance(r, Excludes) and r.product in chosen and r.excludes in chosen:
            out.append(Violation(r.id, f"{r.product} cannot be combined with {r.excludes}"))
        elif isinstance(r, MaxQuantity) and config.get(r.product, 0) > r.max:
            out.append(Violation(r.id, f"at most {r.max} x {r.product}"))
    return out


def blocked_options(catalog: Catalog, config: Configuration) -> dict[str, str]:
    """Products that cannot be added to the current selection, with the reason (direct rules only)."""
    chosen = selected(config)
    blocked: dict[str, str] = {}
    for r in catalog.rules:
        if isinstance(r, Excludes):
            if r.product in chosen and r.excludes not in chosen:
                blocked[r.excludes] = f"excluded by {r.product} (rule {r.id})"
            elif r.excludes in chosen and r.product not in chosen:
                blocked[r.product] = f"excluded by {r.excludes} (rule {r.id})"
    return blocked
