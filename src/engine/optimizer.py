
from itertools import combinations

from src.engine.index import find_candidates
from src.engine.models import Evaluation, Item, Option

MAX_BUNDLES = 3


# --- The basket --------------------------------------------------------------

def read_basket(catalog, codes):
    """Split the basket into items we can price and items we cannot."""
    ordered = []
    not_evaluated = []
    for code in codes:
        service = catalog.services.get(code)
        if service is None or service.price is None:
            not_evaluated.append(code)
            continue
        tests = catalog.openable.get(code, {code: 1})  # open profiles into tests
        ordered.append(Item(code, service.name, service.price, tests))
    return ordered, not_evaluated


def count_tests(ordered):
    """{test code: how many are needed}"""
    needed = {}
    for item in ordered:
        for test, quantity in item.tests.items():
            needed[test] = needed.get(test, 0) + quantity
    return needed


def find_duplicates(ordered):
    """Tests that come in through more than one ordered item."""
    seen = set()
    duplicates = set()
    for item in ordered:
        duplicates |= seen & set(item.tests)
        seen |= set(item.tests)
    return sorted(duplicates)


# --- Pricing one option ------------------------------------------------------

def buy_separately(catalog, ordered, covered):
    """What still has to be bought after the bundles.

    `covered` is {test code: quantity} that the chosen bundles provide.
    """
    available = dict(covered)
    items = []
    for item in ordered:
        missing = {}
        for test, needed in item.tests.items():
            used = min(needed, available.get(test, 0))
            if used:
                available[test] -= used
            if needed > used:
                missing[test] = needed - used

        if not missing:
            continue

        # Cheaper of: only the missing tests, or the item as it was ordered
        singles_price = sum(catalog.services[t].price * q for t, q in missing.items())
        if singles_price < item.price:
            for test, quantity in missing.items():
                service = catalog.services[test]
                items += [Item(test, service.name, service.price, {test: 1})] * quantity
        else:
            items.append(item)
    return items


# --- Trying combinations -----------------------------------------------------

def find_options(catalog, ordered, candidates, current_total):
    """Every combination of up to 3 bundles that is cheaper than the basket."""
    needed = count_tests(ordered)

    # For speed, remember only the ordered tests that each bundle provides
    useful = {b.code: {t: q for t, q in b.atoms.items() if t in needed} for b in candidates}

    totals = {}  # (bundle codes) -> total price
    options = []
    for size in range(MAX_BUNDLES + 1):
        for bundles in combinations(candidates, size):
            bundle_cost = sum(b.price for b in bundles)
            if bundle_cost >= current_total:
                continue

            covered = {}
            for bundle in bundles:
                for test, quantity in useful[bundle.code].items():
                    covered[test] = covered.get(test, 0) + quantity

            items = buy_separately(catalog, ordered, covered)
            total = bundle_cost + sum(item.price for item in items)

            codes = tuple(b.code for b in bundles)
            totals[codes] = total

            if total >= current_total:
                continue
            # Every bundle must earn its place: without it, the price must go up
            if any(totals[codes[:i] + codes[i + 1:]] <= total for i in range(size)):
                continue

            extra_tests = {t for b in bundles for t in b.atoms} - set(needed)
            options.append(Option(
                bundles=list(bundles),
                items=items,
                total=total,
                saving=current_total - total,
                extra_tests=sorted(extra_tests),
            ))
    return options


def rank(options):
    """Lowest price first, then fewest extra tests, then fewest bundles."""
    options = sorted(
        options,
        key=lambda o: (o.total, len(o.extra_tests), len(o.bundles), [b.code for b in o.bundles]),
    )

    # Show options with the same price and the same tests only once
    seen = set()
    unique = []
    for option in options:
        tests = {t for b in option.bundles for t in b.atoms}
        tests |= {t for item in option.items for t in item.tests}
        key = (option.total, frozenset(tests))
        if key not in seen:
            seen.add(key)
            unique.append(option)
    return unique


def evaluate(catalog, index, codes, top=3):
    """The one function the rest of the app calls."""
    ordered, not_evaluated = read_basket(catalog, codes)
    current_total = sum(item.price for item in ordered)
    candidates = find_candidates(index, count_tests(ordered), current_total)
    options = rank(find_options(catalog, ordered, candidates, current_total))

    return Evaluation(
        current_total=current_total,
        options=options[:top],
        not_evaluated=not_evaluated,
        duplicates=find_duplicates(ordered),
    )
