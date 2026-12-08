
def build_index(bundles):
    index = {}
    for bundle in bundles:
        for test in bundle.atoms:
            index.setdefault(test, []).append(bundle)
    return index


def find_candidates(index, tests, max_price):
    candidates = {}
    for test in tests:
        for bundle in index.get(test, []):
            if bundle.price < max_price:
                candidates[bundle.code] = bundle  # keyed by code, so no repeats
    return list(candidates.values())
