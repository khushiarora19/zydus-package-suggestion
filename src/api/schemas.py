"""The shape of what goes into the API and what comes out."""

from pydantic import BaseModel


class ServiceOut(BaseModel):
    code: str
    name: str
    department: str
    price: float | None


class BasketIn(BaseModel):
    revision: int              # goes up on every basket change, sent back unchanged
    codes: list[str]           # a code listed twice means quantity 2


class TestOut(BaseModel):
    code: str
    name: str


class BundleOut(BaseModel):
    code: str
    name: str
    kind: str                  # "PACKAGE" or "PROFILE"
    price: float
    covers: list[TestOut]      # ordered tests it provides
    extras: list[TestOut]      # tests it provides that were not ordered


class ItemOut(BaseModel):
    code: str
    name: str
    price: float


class OptionOut(BaseModel):
    bundles: list[BundleOut]
    items: list[ItemOut]       # still billed individually
    total: float
    saving: float
    saving_percent: float
    extra_count: int


class EvaluationOut(BaseModel):
    revision: int
    current_total: float
    tests_ordered: int
    options: list[OptionOut]
    not_evaluated: list[TestOut]
    duplicates: list[TestOut]
