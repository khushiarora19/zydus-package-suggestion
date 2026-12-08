# AGENTS.md

## Project Description

A live hospital package recommendation engine for Zydus Hospital that evaluates a clinician's active CPOE order basket in real time and recommends a more cost-effective package (or package/profile combination with optional additional services) that is beneficial to the patient.

- **Scope:** Focused on retail outpatient (OP) health checkup, wellness, and diagnostic packages covering labs, non-radiology investigations, and consultations. Excludes surgical/inpatient (IP) packages, radiology-only packages, and restricted corporate/insurance/expired plans.
- **Core Approach:** Normalize and atomize composite services/profiles and package components into canonical atomic units, index packages via an inverted index (`atom -> packages`), and find cheaper coverage by trying every combination of up to 3 packages/profiles, with the remaining tests billed individually.
- **Live Advisory Behaviour:** Stateless, low-latency evaluation triggered on debounced basket changes (with revision tracking), returning ranked alternatives sorted by lowest patient payable, fewest extra components, and fewest packages.
- **Master Data (`master/raw/`):** Raw JSON exports from the HIS — package list, package composition (BOM), package tariffs, service list, service composition (profile decompositions) and service tariffs. Raw files are never modified; cleaning builds new in-memory tables.

## Behavioral Preferences

- **Context Source:** The tech stack, environment setup, tools used, and a top-level directory structure will be provided in `AGENTS.md` itself. Do not infer or run bash commands to gather environment context or waste time checking virtual environments or libraries. For Python projects, refer to `pyproject.toml`.

- **Focused Execution & Multi-File Changes:** When I give you a task, focus on that specific task without deviating or doing unnecessary work. If a requirement is genuinely ambiguous, ask a brief clarifying question instead of guessing. For architectural or multi-file changes, briefly outline the plan and wait for my approval before writing code. Keep the explanation simple and concise, focusing on the high-level overview and system behavior—do not list file-by-file changes.

- **Simple Tasks or Changes:** Execute them quickly and immediately.

- **Coding Preferences:** I prefer minimal implementations of core modules. Do not add exception handling or other non-functional features in the initial iterations.

- **Notebook Workflow:** I am new to this and want to understand each step. Explain in simple terms and give code in chat. Only add or edit notebook cells when I explicitly say so. Never modify `master/raw/`. Anything affecting accuracy is checked in a notebook and verified by me before it goes into the engine.

## Tech Stack and Setup Information

- **Language & Packaging:** Python 3.12+, managed with `uv` (`pyproject.toml`).
- **API Microservice:** FastAPI, Uvicorn, Pydantic v2 (stateless REST API with OpenAPI docs).
- **Core Engine:** Pure Python in-memory catalog & inverted index loaded from `master/` exports.
- **Prototype UI:** Wired HTML/JS CPOE mockup (`static/index.html`) served directly by FastAPI via `fetch()` until connected to the ZYONE frontend.
- **Run Commands:**
  - Install dependencies: `uv sync`
  - Run server: `uv run uvicorn src.api.main:app --reload`

## Data Cleaning Status (`notebooks/preprocessing.ipynb`)

Cleaning is done package by package (never row by row). Each bundle table is built in memory; nothing is saved to disk yet.

- **`package_bundles` (56 packages, done):**
  - Category is HEALTH_CHECKUP, DIAGNOSTICS or MEDICAL.
  - Name is not a client, other-unit, procedure or camp package.
  - Priced in the package tariff with rate ≥ 10 (the package tariff price wins over the service tariff).
  - Has at least one real SERVICE part.
  - No non-OP part (pharmacy, "any service of this type", bed charges, IP visit, admission).
  - Not labelled corporate, pre-employment or promotional in `service_list`.
- **`profile_bundles` (65 profiles, done):**
  - Profile is `caseTypeCode == PROFILE` and has at least one test.
  - Published, priced with rate ≥ 10, and every test inside exists in `service_list`.
  - Name has no research, ICU, L&T, donor, recipient, transplant or sterility keyword.
  - Has at least 2 tests.
  - `atoms` column = `{test code: quantity}` built from SINGLE members only (nested profiles are already flattened in the raw file).
- **Services are not cleaned into a table.** The engine looks them up from `service_list` joined to `service_tariff_list` on `serviceCode`. A basket item with no valid price gets no saving claim.
- **Engine (version 1 built):** `src/engine/loader.py` repeats these filters (keep the two in step by hand) and also opens packages into single tests. API and screens are working.
- **Deferred:** package gender fix, edge cases (multi-day packages `DIAB00002`, `DIAB00003`, `HCP0000032`, `HCP0000125`; very cheap `ZYHPKG016`, `HCPPKG0151`), no `effectiveTo` filter (dates unreliable).
- **To confirm with hospital:** client keyword list, meaning of `isPublish=False`, "L&T" and "ZHAH" names, inverted gender codes, 14 service codes missing from `service_list`.

## Directory Structure (High-Level Overview)

```text
zydus-package-suggestion/
├── AGENTS.md
├── pyproject.toml
├── master/
│   └── raw/                    # HIS JSON master exports (read-only: packages, BOM, tariffs, services, profiles)
├── notebooks/                  # Data cleaning notebooks (preprocessing.ipynb -> package_bundles, profile_bundles)
├── docs/                       # Data analysis notes and filter decisions
├── scripts/                    # Helper scripts run by hand (e.g. fetching master data)
├── src/
│   ├── engine/                 # Pure Python recommendation engine (no FastAPI imports)
│   │   ├── models.py           # Core domain data models
│   │   ├── loader.py           # Master JSON ingestion, filtering, and normalization
│   │   ├── index.py            # Inverted index (atom -> packages/profiles)
│   │   └── optimizer.py        # Combination search and deterministic alternative ranker
│   └── api/                    # Thin FastAPI microservice layer
│       ├── main.py             # FastAPI app, startup catalog load, static mockup mount
│       ├── routes.py           # /health, /services/search, /recommendations/evaluate
│       └── schemas.py          # Pydantic request/response contracts
└── static/                     # Wired HTML/JS CPOE mockup for local interactive testing
```
