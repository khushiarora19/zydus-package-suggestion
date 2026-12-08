
import json
from collections import Counter
from pathlib import Path

from src.engine.models import Bundle, Catalog, Service

RAW = Path(__file__).resolve().parents[2] / "master" / "raw"

MIN_RATE = 10

# --- Package filters ---------------------------------------------------------

ALLOWED_CATEGORIES = {"HEALTH_CHECKUP", "DIAGNOSTICS", "MEDICAL"}

PACKAGE_NAME_KEYWORDS = (
    # client packages
    "ADANI", "ABC PROCESS", "AIA ENGINEERING", "AIA HEALTH", "APISYN", "AXIOBIO",
    "BPCL", "CAIRN", "DELOITTE", "DGCA", "EDII", "EMPLOYEE", "ENDRESS",
    "GAIL", "GROWTHSPIRIT", "GUJARAT GAS", "GUJARAT STATE PETROLEUM", "GVFL",
    "IL&FS", "INTERACTIVE MANPOWER", "IRM ENERGY", "ITC HOTEL", "KAJIMA",
    "LOXIM", "MERADOC", "MIZUHO", "NSE ", "ORION HEALTH", "POWERGRID",
    "PRE EMPLOYEMENT", "PVT LTD", "PVT.LTD", "RBI", "RELIANCE", "SKH",
    "STEEL AUTHORITY", "STOVEC", "SUZUKI", "TASK ADVISORY", "UNICHARM",
    "VALET STAFF", "VISIT HEALTH", "ZYDUS CORPORATE PARK",
    # other units
    "ZHAN", "ZHV",
    # procedures
    "TRANSPLANT", "THROMBIN INJECTION", "BIOPSY", "DRAIN INSERTION", "LIVER RECIPIENT",
    # camps
    "CAMP",
)

NON_OP_LINK_TYPES = {"ALL_PHARMACY", "SERVICE_TYPE"}
NON_OP_CLASSES = {"BED_CHARGES", "MEDICINE_CONSUMABLES", "IP_VISIT"}
NON_OP_SERVICE_CODES = {"ADM0000003"}  # admission fees

EXCLUDED_LABELS = {
    "CORPORATE_HEALTH_CHECKUP",
    "PRE_EMPLOYMENT_HEALTH_CHECKUP",
    "PROMOTIONAL_HEALTH_CHECKUP",
}

# --- Profile filters ---------------------------------------------------------

PROFILE_NAME_KEYWORDS = (
    "RESEARCH ONLY", "L&T", "ICU", "DONOR", "RECIPIENT", "TRANSPLANT", "STERILITY TESTING",
)


# --- Small helpers -----------------------------------------------------------

def read(name):
    """Read one raw master file."""
    with open(RAW / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def tidy(name):
    """Remove extra spaces and tabs from a name."""
    return " ".join(name.split())


def valid_price(tariff):
    """The rate if it can be used, otherwise None."""
    if tariff["priceStatus"] == "PRICED" and tariff["rate"] >= MIN_RATE:
        return float(tariff["rate"])
    return None


def has_keyword(name, keywords):
    name = tidy(name).upper()
    return any(word in name for word in keywords)


# --- Services ----------------------------------------------------------------

def load_services(service_rows):
    """Every service a doctor can search, with its price."""
    tariffs = {t["serviceCode"]: t for t in read("service_tariff_list")}
    services = {}
    for row in service_rows:
        code = row["serviceCode"]
        services[code] = Service(
            code=code,
            name=tidy(row["serviceName"]),
            department=row["serviceTypeName"],
            price=valid_price(tariffs[code]),
        )
    return services


# --- Profiles ----------------------------------------------------------------

def load_profile_tests():
    """Atomize: {profile code: {test code: quantity}}.

    Only SINGLE members are tests. Nested profiles are already listed flat in the raw file.
    """
    profile_tests = {}
    for row in read("service_master_composition"):
        if row.get("caseTypeCode") != "PROFILE":
            continue
        tests = Counter(m["serviceCode"] for m in row["members"] if m["caseTypeCode"] == "SINGLE")
        if tests:
            profile_tests[row["serviceCode"]] = dict(tests)
    return profile_tests


def find_openable_profiles(profile_tests, services):
    """An ordered profile can be opened only if every test inside has a price."""
    openable = {}
    for code, tests in profile_tests.items():
        if all(test in services and services[test].price for test in tests):
            openable[code] = tests
    return openable


def load_profile_bundles(profile_tests, services, published):
    """Profiles that may be recommended."""
    bundles = []
    for code, tests in profile_tests.items():
        service = services[code]
        if len(tests) < 2:                                       # just a renamed test
            continue
        if code not in published:
            continue
        if service.price is None:
            continue
        if not all(test in services for test in tests):          # unknown test inside
            continue
        if has_keyword(service.name, PROFILE_NAME_KEYWORDS):
            continue
        bundles.append(Bundle(code, service.name, "PROFILE", service.price, tests))
    return bundles


# --- Packages ----------------------------------------------------------------

def is_outpatient(parts):
    """At least one real service, and nothing that only an inpatient can use."""
    has_service = any(part["linkType"] == "SERVICE" for part in parts)
    has_non_op = any(
        part["linkType"] in NON_OP_LINK_TYPES
        or part.get("classificationCode") in NON_OP_CLASSES
        or part.get("serviceCode") in NON_OP_SERVICE_CODES
        for part in parts
    )
    return has_service and not has_non_op


def atomize_package(parts, profile_tests):
    """Open the profiles inside a package and add up repeated tests."""
    atoms = Counter()
    for part in parts:
        if part["linkType"] != "SERVICE":                        # e.g. "any MRI"
            continue
        code = part["serviceCode"]
        quantity = part.get("quantity") or 1
        tests = profile_tests.get(code, {code: 1})               # a single test is itself
        for test, count in tests.items():
            atoms[test] += count * quantity
    return dict(atoms)


def load_package_bundles(compositions, profile_tests, service_rows):
    """Packages that may be recommended."""
    tariffs = {t["packageCode"]: t for t in read("package_tariff_list")}
    # Each package also has its own row in the service list, which carries a label
    labels = {str(row["serviceId"]): row["serviceClassificationCode"] for row in service_rows}

    bundles = []
    for row in read("package_list"):
        code = row["packageCode"]
        price = valid_price(tariffs[code])
        parts = compositions[code]["inclusions"]
        label = labels.get(str(compositions[code].get("serviceId")))

        if row["packageCategoryCode"] not in ALLOWED_CATEGORIES:
            continue
        if has_keyword(row["packageName"], PACKAGE_NAME_KEYWORDS):
            continue
        if price is None:
            continue
        if not is_outpatient(parts):
            continue
        if label in EXCLUDED_LABELS:
            continue

        atoms = atomize_package(parts, profile_tests)
        bundles.append(Bundle(code, tidy(row["packageName"]), "PACKAGE", price, atoms))
    return bundles


# --- Everything together -----------------------------------------------------

def load_names(compositions, services):
    """code -> name. Some package tests are missing from the service list."""
    names = {}
    for composition in compositions.values():
        for part in composition["inclusions"]:
            if part["linkType"] == "SERVICE":
                names[part["serviceCode"]] = part["serviceName"]
    for code, service in services.items():
        names[code] = service.name
    return names


def load_catalog():
    service_rows = read("service_list")
    compositions = {c["packageCode"]: c for c in read("package_master_composition")}
    published = {row["serviceCode"] for row in service_rows if row["isPublish"]}

    services = load_services(service_rows)
    profile_tests = load_profile_tests()

    return Catalog(
        services=services,
        packages=load_package_bundles(compositions, profile_tests, service_rows),
        profiles=load_profile_bundles(profile_tests, services, published),
        openable=find_openable_profiles(profile_tests, services),
        names=load_names(compositions, services),
    )
