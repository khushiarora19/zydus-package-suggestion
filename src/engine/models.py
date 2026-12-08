
from dataclasses import dataclass


@dataclass(frozen=True)
class Service:
    code: str
    name: str
    department: str
    price: float | None          # None = no valid price, cannot be evaluated


@dataclass(frozen=True)
class Bundle:
    code: str
    name: str
    kind: str                    # "PACKAGE" or "PROFILE"
    price: float
    atoms: dict[str, int]        # test code -> quantity


@dataclass(frozen=True)
class Catalog:
    services: dict[str, Service]             # everything a doctor can search
    packages: list[Bundle]                   # may be recommended
    profiles: list[Bundle]                   # may be recommended
    openable: dict[str, dict[str, int]]      # ordered profile -> its tests
    names: dict[str, str]                    # code -> name, for display


@dataclass(frozen=True)
class Item:
    """Something billed on its own: an ordered service, or one test bought separately."""
    code: str
    name: str
    price: float
    tests: dict[str, int]        # test code -> quantity


@dataclass(frozen=True)
class Option:
    """One cheaper way to get the basket."""
    bundles: list[Bundle]        # packages / profiles used
    items: list[Item]            # still bought separately
    total: float
    saving: float
    extra_tests: list[str]       # received but not ordered


@dataclass(frozen=True)
class Evaluation:
    current_total: float         # the basket as ordered
    options: list[Option]        # best first, only cheaper ones
    not_evaluated: list[str]     # codes without a valid price
    duplicates: list[str]        # tests ordered more than once
