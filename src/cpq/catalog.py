"""Catalogue: products, price tiers and configuration rules."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PriceTier(BaseModel):
    """Range pricing: every unit is priced at the tier the total quantity falls in."""

    model_config = ConfigDict(frozen=True)
    min_qty: int = Field(ge=1)
    unit_price: Decimal = Field(ge=0)


class Product(BaseModel):
    model_config = ConfigDict(frozen=True)
    code: str
    name: str
    list_price: Decimal = Field(ge=0)
    tiers: tuple[PriceTier, ...] = ()

    @model_validator(mode="after")
    def _tiers_sorted(self) -> "Product":
        mins = [t.min_qty for t in self.tiers]
        if mins != sorted(set(mins)):
            raise ValueError(f"{self.code}: tiers must have strictly increasing min_qty")
        return self

    def unit_price(self, qty: int) -> Decimal:
        price = self.list_price
        for t in self.tiers:
            if qty >= t.min_qty:
                price = t.unit_price
        return price


class Requires(BaseModel):
    model_config = ConfigDict(frozen=True)
    kind: Literal["requires"] = "requires"
    id: str
    product: str
    requires: str


class Excludes(BaseModel):
    model_config = ConfigDict(frozen=True)
    kind: Literal["excludes"] = "excludes"
    id: str
    product: str
    excludes: str


class MaxQuantity(BaseModel):
    model_config = ConfigDict(frozen=True)
    kind: Literal["max_quantity"] = "max_quantity"
    id: str
    product: str
    max: int = Field(ge=0)


Rule = Annotated[Union[Requires, Excludes, MaxQuantity], Field(discriminator="kind")]


class Catalog(BaseModel):
    model_config = ConfigDict(frozen=True)
    products: tuple[Product, ...]
    rules: tuple[Rule, ...] = ()

    @model_validator(mode="after")
    def _references(self) -> "Catalog":
        codes = [p.code for p in self.products]
        if len(set(codes)) != len(codes):
            raise ValueError("product codes must be unique")
        known = set(codes)
        for r in self.rules:
            refs = [r.product] + ([r.requires] if isinstance(r, Requires) else []) + (
                [r.excludes] if isinstance(r, Excludes) else [])
            missing = [c for c in refs if c not in known]
            if missing:
                raise ValueError(f"rule {r.id} refers to unknown product(s) {missing}")
        return self

    def product(self, code: str) -> Product:
        for p in self.products:
            if p.code == code:
                return p
        raise KeyError(code)
