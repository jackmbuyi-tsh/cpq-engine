from decimal import Decimal
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from cpq.catalog import Catalog
from cpq.configure import blocked_options, check
from cpq.pricing import price

app = FastAPI(title="cpq-engine", version="0.1.0")


class QuoteRequest(BaseModel):
    catalog: Catalog
    configuration: dict[str, int]
    discounts: dict[str, Decimal] = Field(default_factory=dict)


@app.post("/quote")
def quote(body: QuoteRequest) -> dict[str, Any]:
    violations = check(body.catalog, body.configuration)
    result: dict[str, Any] = {
        "valid": not violations,
        "violations": [{"rule": v.rule_id, "message": v.message} for v in violations],
        "blocked": blocked_options(body.catalog, body.configuration),
    }
    if not violations:
        q = price(body.catalog, body.configuration, body.discounts)
        result["lines"] = [
            {"product": l.product, "quantity": l.quantity, "net_unit_price": str(l.net_unit_price),
             "total": str(l.total), "steps": [{"name": s.name, "unit_price": str(s.unit_price)} for s in l.steps]}
            for l in q.lines
        ]
        result["total"] = str(q.total)
    return result
