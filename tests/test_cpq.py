from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from cpq.api import app
from cpq.catalog import Catalog, Excludes, MaxQuantity, PriceTier, Product, Requires
from cpq.configure import blocked_options, check
from cpq.pricing import price

D = Decimal

SERVER_CATALOG = Catalog(
    products=(
        Product(code="CHASSIS", name="2U chassis", list_price=D("2400.00")),
        Product(code="CPU-STD", name="Standard CPU", list_price=D("900.00")),
        Product(code="CPU-HPC", name="High-performance CPU", list_price=D("2100.00")),
        Product(code="PSU-1100", name="1100 W power supply", list_price=D("350.00")),
        Product(code="PSU-750", name="750 W power supply", list_price=D("220.00")),
        Product(code="DRIVE", name="2 TB drive", list_price=D("180.00"),
                tiers=(PriceTier(min_qty=4, unit_price=D("165.00")), PriceTier(min_qty=8, unit_price=D("150.00")))),
    ),
    rules=(
        Requires(id="R1", product="CPU-HPC", requires="PSU-1100"),
        Excludes(id="R2", product="PSU-1100", excludes="PSU-750"),
        Excludes(id="R3", product="CPU-STD", excludes="CPU-HPC"),
        MaxQuantity(id="R4", product="DRIVE", max=8),
        Requires(id="R5", product="DRIVE", requires="CHASSIS"),
    ),
)


def test_valid_configuration_has_no_violations():
    cfg = {"CHASSIS": 1, "CPU-HPC": 2, "PSU-1100": 2, "DRIVE": 4}
    assert check(SERVER_CATALOG, cfg) == []


def test_each_rule_kind_is_enforced():
    v = check(SERVER_CATALOG, {"CPU-HPC": 1, "CPU-STD": 1, "PSU-750": 1, "DRIVE": 9, "NOPE": 1})
    assert sorted(x.rule_id for x in v) == ["R1", "R3", "R4", "R5", "UNKNOWN_PRODUCT"]


def test_direct_exclusions_are_reported_as_blocked():
    assert blocked_options(SERVER_CATALOG, {"CPU-STD": 1}) == {"CPU-HPC": "excluded by CPU-STD (rule R3)"}


def test_catalog_rejects_rules_on_unknown_products():
    with pytest.raises(ValidationError):
        Catalog(products=(Product(code="A", name="A", list_price=D("1")),),
                rules=(Requires(id="X", product="A", requires="B"),))


def test_volume_tiers_and_discount_waterfall():
    q = price(SERVER_CATALOG, {"DRIVE": 8, "CHASSIS": 1}, {"CHASSIS": D("10")})
    chassis, drive = q.lines
    assert [s.unit_price for s in chassis.steps] == [D("2400.00"), D("2160.00")]
    assert [s.name for s in drive.steps] == ["list", "volume tier"]
    assert drive.net_unit_price == D("150.00") and drive.total == D("1200.00")
    assert q.total == D("3360.00") and q.list_total == D("3840.00")


def test_tier_boundaries():
    drive = SERVER_CATALOG.product("DRIVE")
    assert [drive.unit_price(q) for q in (1, 3, 4, 7, 8, 20)] == [D("180.00")] * 2 + [D("165.00")] * 2 + [D("150.00")] * 2


@pytest.mark.xfail(strict=True, reason="Planned work: rule propagation. HPC CPU requires the 1100 W PSU, which excludes the 750 W PSU.")
def test_indirect_exclusion_is_blocked_with_explanation():
    blocked = blocked_options(SERVER_CATALOG, {"CPU-HPC": 1})
    assert "PSU-750" in blocked
    assert "R1" in blocked["PSU-750"] and "R2" in blocked["PSU-750"]


def test_quote_api():
    body = {"catalog": SERVER_CATALOG.model_dump(mode="json"), "configuration": {"CHASSIS": 1, "DRIVE": 4}}
    r = TestClient(app).post("/quote", json=body).json()
    assert r["valid"] is True and r["total"] == "3060.00"
    bad = TestClient(app).post("/quote", json={**body, "configuration": {"DRIVE": 1}}).json()
    assert bad["valid"] is False and bad["violations"][0]["rule"] == "R5"
