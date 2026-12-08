import json
import os
import sys
import time
from pathlib import Path

import httpx

from auth import get_token

# Settings
MASTER_DIR = Path(__file__).parent.parent / "master" / "raw"
API = "external/v1/masters"
client = httpx.Client(base_url=os.environ["BASE_URL"], timeout=60)


# File helpers
def load(file_name):
    return json.loads((MASTER_DIR / file_name).read_text(encoding="utf-8"))


def save(file_name, items):
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    text = json.dumps(items, indent=2, ensure_ascii=False)
    (MASTER_DIR / file_name).write_text(text, encoding="utf-8")
    print(f"Saved {len(items)} items to master/raw/{file_name}")


# API helpers
def get(path, params=None):
    while True:
        response = client.get(f"{API}/{path}", params=params, headers={"Authorization": f"Bearer {get_token()}"})
        if response.status_code != 429:
            break
        wait = int(response.headers.get("x-ratelimit-reset", 60)) + 1
        print(f"Rate limit reached, waiting {wait} seconds")
        time.sleep(wait)
    response.raise_for_status()
    return response.json()["data"]


def fetch_all_pages(path, params):
    items = []
    page = 0
    while True:
        data = get(path, {**params, "page": page, "size": 200})
        items += data["content"]
        print(f"{path}: page {page + 1} of {data['totalPages']}")
        if not data["hasNext"]:
            return items
        page += 1


def fetch_compositions(path, list_file, code_key):
    records = load(list_file)
    items = []
    for number, record in enumerate(records, start=1):
        items.append(get(f"{path}/{record[code_key]}/composition"))
        if number % 100 == 0:
            print(f"{path} compositions: {number} of {len(records)}")
        time.sleep(0.1)
    return items


# Masters
def fetch_services():
    return fetch_all_pages("service-list", {"serviceType": "ALL", "visitType": "OPD"})


def fetch_packages():
    return fetch_all_pages("package-list", {"visitType": "OPD", "ratesIncluded": "true"})


def fetch_service_tariffs():
    return fetch_all_pages("service-tariffs", {"serviceType": "ALL", "visitType": "OPD", "rateType": "CASH"})


def fetch_package_tariffs():
    return fetch_all_pages("package-tariffs", {"visitType": "OPD", "rateType": "CASH"})


def fetch_service_compositions():
    return fetch_compositions("service-list", "service_list.json", "serviceCode")


def fetch_package_compositions():
    return fetch_compositions("package-list", "package_list.json", "packageCode")


FETCHES = {
    "services": (fetch_services, "service_list.json"),
    "packages": (fetch_packages, "package_list.json"),
    "service_tariffs": (fetch_service_tariffs, "service_tariff_list.json"),
    "package_tariffs": (fetch_package_tariffs, "package_tariff_list.json"),
    "service_master_composition": (fetch_service_compositions, "service_master_composition.json"),
    "package_master_composition": (fetch_package_compositions, "package_master_composition.json"),
}


# Run
for name in sys.argv[1:] or FETCHES:
    fetch, file_name = FETCHES[name]
    save(file_name, fetch())
