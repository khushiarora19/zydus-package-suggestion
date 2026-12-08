"""The three endpoints."""

from fastapi import APIRouter, Query, Request

from src.api.schemas import (
    BasketIn,
    BundleOut,
    EvaluationOut,
    ItemOut,
    OptionOut,
    ServiceOut,
    TestOut,
)
from src.engine.optimizer import count_tests, evaluate, read_basket

router = APIRouter()


def named(catalog, codes):
    """Turn test codes into {code, name} pairs."""
    return [TestOut(code=code, name=catalog.names.get(code, code)) for code in codes]


def to_option(catalog, option, ordered_tests, current_total):
    """Turn an engine option into the API answer."""
    bundles = []
    for bundle in option.bundles:
        bundles.append(BundleOut(
            code=bundle.code,
            name=bundle.name,
            kind=bundle.kind,
            price=bundle.price,
            covers=named(catalog, [t for t in bundle.atoms if t in ordered_tests]),
            extras=named(catalog, [t for t in bundle.atoms if t not in ordered_tests]),
        ))
    return OptionOut(
        bundles=bundles,
        items=[ItemOut(code=i.code, name=i.name, price=i.price) for i in option.items],
        total=option.total,
        saving=option.saving,
        saving_percent=round(100 * option.saving / current_total, 1),
        extra_count=len(option.extra_tests),
    )


@router.get("/health")
def health(request: Request):
    catalog = request.app.state.catalog
    return {
        "services": len(catalog.services),
        "packages": len(catalog.packages),
        "profiles": len(catalog.profiles),
    }


@router.get("/services/search")
def search_services(request: Request, q: str = Query(min_length=2)) -> list[ServiceOut]:
    """Services whose code or name contains every typed word."""
    words = q.upper().split()
    matches = []
    for service in request.app.state.catalog.services.values():
        text = f"{service.code} {service.name}".upper()
        if all(word in text for word in words):
            matches.append(service)

    # Names that start with what was typed come first, then shorter names
    matches.sort(key=lambda s: (not s.name.upper().startswith(q.upper()), len(s.name)))
    return [ServiceOut(**vars(service)) for service in matches[:15]]


@router.post("/recommendations/evaluate")
def evaluate_basket(request: Request, basket: BasketIn) -> EvaluationOut:
    catalog = request.app.state.catalog
    result = evaluate(catalog, request.app.state.index, basket.codes)

    ordered, _ = read_basket(catalog, basket.codes)
    ordered_tests = count_tests(ordered)

    return EvaluationOut(
        revision=basket.revision,
        current_total=result.current_total,
        tests_ordered=len(ordered_tests),
        options=[to_option(catalog, o, ordered_tests, result.current_total) for o in result.options],
        not_evaluated=named(catalog, result.not_evaluated),
        duplicates=named(catalog, result.duplicates),
    )
