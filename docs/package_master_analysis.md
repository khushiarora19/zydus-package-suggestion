# Package Master Analysis — what to remove, and why

Source: `master/raw/package_list.json`, `package_tariff_list.json`, `package_master_composition.json` (600 packages), cross-checked against `service_tariff_list.json`.
Yardstick: the scope in `AGENTS.md` — *retail OP health-checkup / wellness / diagnostic packages (labs, non-radiology investigations, consultations); exclude surgical/IP, radiology-only, and restricted corporate / insurance / expired plans.*

A per-package decision for all 600 rows is in [package_decisions.csv](package_decisions.csv) (columns `decision` and `reason`).

---

## 1. Result at a glance

| Decision | Count | Meaning |
|---|---|---|
| **REMOVE** | **522** | Fails the project scope on an objective, checkable basis |
| **REVIEW** | **19** | Probably in scope but needs a hospital/clinical decision (see §5) |
| **KEEP** | **59** | Retail OP packages — the working catalog for the engine |
| Total | 600 | |

Every package gets exactly one reason — the **first** rule it matches, in the order below.

| Rule | Basis (field used) | Packages removed |
|---|---|---|
| R1 | `packageCategoryCode` is `SURGICAL` or `DAY_CARE` | 295 |
| R2 | Every component is `RADIOLOGY` (composition file) | 9 |
| R3 | Therapeutic / procedural package (by `packageCode` prefix) or no components | 71 |
| R4 | Rate is 0 or a placeholder (0.01) (tariff file) | 5 |
| R5 | Employer / corporate-client specific (by `packageName`) | 142 |
| | **Total REMOVE** | **522** |

> R3 and R5 also catch a few packages that sit in the SURGICAL category (63 and 5 respectively), because the more specific rule is applied before the category rule. Of the 229 packages in the two in-scope categories (HEALTH_CHECKUP 202 + DIAGNOSTICS 27), **159 are removed, 12 need review, 58 are kept** — the category label alone is *not* enough to trust.

---

## 2. What the data looks like (and which columns are useless)

| Fact | Value | Consequence |
|---|---|---|
| Rows / unique `packageCode` / unique `packageName` | 600 / 600 / 600 | No duplicate keys — safe to key on `packageCode` |
| `packageCategoryCode` | SURGICAL 358, HEALTH_CHECKUP 202, DIAGNOSTICS 27, DAY_CARE 12, MEDICAL 1 | 62% of the file is out of scope on category alone |
| `packageTypeCode` | VARIABLE 540, FIXED 60 | Not a scope signal (both appear in checkups) |
| `rateType` / `currency` / `priceStatus` | all CASH / INR / PRICED | The export has **no** insurance or corporate tariff, so "corporate" cannot be read from a field |
| `effectiveFrom` / `effectiveTo` | all 2020-01-01 / all null | The "expired plans" exclusion **cannot be applied** from this file — no package has an end date |
| `applicableVisitCodes`, `allowableVisitCount` | all null | Useless columns — ignore |
| `durationDays` | 1 day for 428; up to 365 | Multi-day ≈ inpatient or programme, not a single-visit basket match |
| Zero-rate packages | 49 (45 surgical, 3 checkup, 1 diagnostics) | Tariff file itself warns `ZERO_RATE: treat as unpriced` |
| Packages with 0 components | 64 (58 surgical, 6 day-care) | Nothing to atomize → can never be matched |
| `truncated` flag in composition | false for all 600 | Composition lists are complete |

---

## 3. Removal rules in detail

### R1 — Surgical / Day-care category (295 removed on this rule alone)

* **Basis:** `packageCategoryCode in (SURGICAL, DAY_CARE)` → 370 packages (358 + 12).
* **Why remove:** AGENTS.md excludes surgical/inpatient packages. The data confirms these are not OP baskets: 160 of the 358 surgical packages are multi-day (`durationDays > 1`), 45 have a zero rate, 58 have no components, and their codes are specialty-procedure prefixes (`CRDPKG`, `ONCPKG`, `GYNPKG`, `ORTPKG`, `PPN…` — angioplasty, hysterectomy, septoplasty…). A clinician's OP lab/consult basket will never legitimately resemble them, and including them only bloats the inverted index with procedure-only atoms.
* **Exception:** 7 packages filed as SURGICAL look like real OP checkups → moved to REVIEW (§5).

### R2 — Radiology-only (9)

* **Basis:** every inclusion in the composition file has `serviceTypeCode = RADIOLOGY`, or the package is a named mammogram/pan-scan.
* **Why remove:** explicit exclusion in the scope ("radiology-only packages"). Radiology is outside the lab/investigation/consult universe the engine optimizes over.

| packageCode | packageName | rate (INR) |
|---|---|---|
| `MMG0001` | BILATERAL MAMMOGRAM | 3,100.00 |
| `CTSPKG0005` | CARDIAC TRANSPLANT RADIOLOGY PROFILE | 17,000.00 |
| `MMG0002` | MMG-UNILATERAL MAMMOGRAM | 1,750.00 |
| `CTSPKG0001` | PAN SCAN A | 6,000.00 |
| `CTSPKG0006` | PAN SCAN B | 10,200.00 |
| `CTSPKG0002` | PAN SCAN B1 | 10,200.00 |
| `CTSPKG0003` | PAN SCAN B2 | 11,200.00 |
| `CTSPKG0004` | PAN SCAN C | 16,600.00 |
| `CTSPKG0007` | PAN SCAN C_ZHV | 16,600.00 |

### R3 — Therapeutic / procedural / empty (71; 8 sit in the DIAGNOSTICS category)

* **Basis:** `packageCode` prefix `INTPKG` (interventional), `ONCPKG` (oncology), `RNTPKG` (radio-nuclide therapy), `PHYPKG` / `ZHCPKG0000x` (physiotherapy), `HPB` (transplant work-up), plus `PPN000112` (dialysis), `GYNPKG0038/0039` (IVF cycles).
* **Why remove:** these are treatments or procedures, not diagnostic/wellness bundles. Several have **no components at all** (dialysis, physiotherapy), several carry an `ALL_PHARMACY` amount-cap line (biopsies, drains, liver-recipient work-up) — i.e. open-ended billing that cannot be set-covered against a basket of atomic services.
* The 8 mislabelled as DIAGNOSTICS (the ones a category-only filter would wrongly keep):

| packageCode | packageName | rate (INR) |
|---|---|---|
| `INTPKG0006` | Complex USG Guided biopsy | 18,500.00 |
| `INTPKG0008` | CT Guided Biopsy | 19,500.00 |
| `INTPKG0009` | CT Guided drain Insertion | 19,500.00 |
| `HPB0000012` | LIVER RECIPIENT ASSESSMENT-FEMALE | 100,000.00 |
| `HPB0000011` | LIVER RECIPIENT ASSESSMENT-MALE | 100,000.00 |
| `INTPKG0005` | Simple USG Guided Biopsy | 16,500.00 |
| `INTPKG0007` | USG Guided Drain insertion (pigtail) | 17,500.00 |
| `INTPKG0032` | USG GUIDED THROMBIN INJECTION | 10,000.00 |

### R4 — Zero or placeholder price (5)

* **Basis:** tariff `rate <= 0.01`.
* **Why remove:** the engine ranks by lowest patient payable. A free package would win every comparison and recommend a plan nobody can actually be sold. These are also internal/staff/camp offerings (not retail).

| packageCode | packageName | rate (INR) |
|---|---|---|
| `ONSPKG0002` | LUNG SCREENING CAMP | 0.00 |
| `HCP0000076` | NEW ZYDUS ANNUAL HEALTH CHECK-UP | 0.01 |
| `PKGAH001` | STAFF SCREENING | 0.00 |
| `HCP0000007` | ZYDUS PRE EMPLOYMENT HEALTH CHECKUP | 0.00 |
| `HCP0000176` | ZYDUS PRE EMPLOYMENT HEALTH CHECKUP SITAPUR | 0.00 |

### R5 — Employer / corporate-client packages (142)

* **Basis:** `packageName` contains an employer or client name (ITC, NSE, Adani Wilmar, BPCL, Reliance, Mizuho, Deloitte/RBI via Visit Health, …) or is a Zydus-internal employee plan. There is **no flag** for this in the export (every rate type is CASH), so this is **name-based** — see caveat in §7.
* **Why remove:** AGENTS.md excludes "restricted corporate" plans. These are contract-priced for one company's employees, are typically age/gender-banded (e.g. "ABOVE 40 YEARS FEMALE"), and a retail walk-in is not entitled to them. Recommending one would quote a price the patient cannot get. They are also the main source of near-duplicates (identical component lists, e.g. 7 BPCL plans collapse into 3 distinct component sets), which would clutter the ranked alternatives.
* This is the biggest single exclusion inside the in-scope categories (137 of 159).

| Client | # | packageCodes |
|---|---|---|
| ADANI WILMAR | 10 | `HCP0000195`, `HCP0000196`, `HCP0000197`, `HCP0000198`, `HCP0000199`, `HCP0000200`, `HCP0000201`, `HCP0000202`, `HCP0000203`, `HCP0000204` |
| AIA Engineering | 7 | `HCP0000133`, `HCP0000135`, `HCP0000194`, `HCP0000209`, `HCP0000220`, `HCP0000275`, `HCP0000276` |
| BPCL | 10 | `ZHCPA00149`, `ZHCPA00150`, `ZHCPA00151`, `ZHCPA00152`, `ZHCPA00153`, `ZHCPA00154`, `ZHCPA00155`, `ZHCPA00156`, `ZHCPA00157`, `ZHCPA00158` |
| Cairn | 2 | `ZHKPKG000022`, `ZHKPKG000023` |
| Deloitte / Visit Health (RBI, Deloitte) | 11 | `HCP000342`, `HCP000343`, `HCP000344`, `HCP000345`, `HCP000346`, `HCP000347`, `HCP000348`, `HCP000349`, `HCP000350`, `HCP000351`, `HCP000352` |
| ZHAH RBI | 4 | `ZHCPA00144`, `ZHCPA00145`, `ZHCPA00146`, `ZHCPA00147` |
| Endress+Hauser | 4 | `HCPPKG0108`, `HCPPKG0109`, `HCPPKG0148`, `HCPPKG0149` |
| GAIL | 2 | `HCP000288`, `HCP000289` |
| GVFL | 5 | `HCP000314`, `HCP000315`, `HCP000316`, `HCP000317`, `HCP000318` |
| Gujarat Gas / GSPC (ZHAN_) | 4 | `ZHCP0000130`, `ZHCP0000131`, `ZHCP0000152`, `ZHCP0000153` |
| HPCL | 2 | `HCP0000056`, `HCP0000057` |
| IL&FS | 1 | `HCP0000112` |
| Interactive Manpower | 3 | `HCP0000371`, `HCP0000372`, `HCP0000373` |
| IRM Energy | 2 | `HCP0000364`, `HCP0000365` |
| ITC Hotel | 6 | `HCP0000184`, `HCP0000185`, `HCP0000186`, `HCP0000187`, `HCP0000188`, `HCP0000189` |
| Kajima / Unicharm | 4 | `ZHKPKG000020`, `ZHKPKG000021`, `ZHKPKG000024`, `ZHKPKG000025` |
| Loxim | 5 | `HCP000243`, `ZHLOXPKG0001`, `ZHLOXPKG0002`, `ZHLOXPKG0003`, `ZHLOXPKG0004` |
| Meradoc | 4 | `HCP0000216`, `HCP0000217`, `HCP0000218`, `HCP0000219` |
| Milacron | 2 | `HCP0000095`, `HCP0000096` |
| Mizuho Bank | 5 | `HCP0000277`, `HCP0000278`, `HCP0000279`, `HCP0000280`, `HCP0000281` |
| NSE (Clearing, Ahmedabad, Gandhinagar) | 12 | `HCP0000160`, `HCP0000161`, `HCP0000190`, `HCP0000191`, `HCP0000192`, `HCP0000193`, `HCP0000301`, `HCP0000374`, `HCP0000375`, `HCP0000376`, `HCP0000377`, `HCP0000378` |
| Powergrid | 2 | `HCP000340`, `HCP000341` |
| Reliance Vraj | 4 | `HCP0000367`, `HCP0000368`, `HCP0000369`, `HCP0000387` |
| Steel Authority of India | 2 | `HCPPKG140`, `HCPPKG141` |
| Stovec | 3 | `HCP000299`, `HCP000300`, `HCP000301` |
| Suzuki Motors | 4 | `HCP000353`, `HCP000354`, `HCP000355`, `HCP000356` |
| Task Advisory | 3 | `HCP0000384`, `HCP000285`, `HCP000286` |
| ZHAH-SKH / SKH Y-TEC | 6 | `HCP000332`, `ZHCP0000132`, `ZHCP0000133`, `ZHCP0000134`, `ZHCP0000135`, `ZHCP0000136` |
| Zydus internal (pre-employment / annual / hospira / corporate park / staff) | 3 | `HCP0000008`, `HCP000038`, `HCP100207` |
| Other single-client plans (ABC, Apisyn, Axiobio, EDII, Growthspirit, Orion, Checkmate, Valet) | 10 | `ABCHCPA04251`, `HCP0000080`, `HCP0000084`, `HCP0000150`, `HCP0000151`, `HCP0000211`, `HCP0000381`, `HCP0000388`, `HCP000270`, `HCP000361` |

---

## 4. KEEP — the retail catalog (59)

Generic, non-client packages: Standard / Silver / Gold / Platinum Wellness (M/F), Women's Wellness, Senior Citizen Wellness & Profile, Complete Body Profile, Master Health Plan, Cardiac Screening, Heart / Liver / Diabetic check-ups and care plans (Basic → Comprehensive), Cancer Profile, CEO Plus plans, Well Woman, specialty clinic packages (Fever, Chest Pain, Heat Stroke, Liver, Dermatology, Paediatric Neurology), Breast Cancer Screening, Vertigo, Fibroscan bundles, SPL Blood Test. The full list is in the CSV (`decision = KEEP`).

---

## 5. REVIEW — needs a hospital decision (19)

| packageCode | packageName | category | rate | flag |
|---|---|---|---|---|
| `HCP0000125` | ADVANCE HEART WELLNESS - FEMALE | HEALTH_CHECKUP | 25,000 | V3 |
| `CMP0000001` | CAMP PACKAGE | HEALTH_CHECKUP | 100 | V2 |
| `HCPPKG0152` | CARDIAC CHECK UP | SURGICAL | 2,500 | V1 |
| `HCP0000032` | COMPLETE WELLNESS - MALE | HEALTH_CHECKUP | 55,000 | V3 |
| `DIAB00002` | COMPREHENSIVE DIABETES PROFILE | DIAGNOSTICS | 10,999 | V3 |
| `HCP000273` | DGCA BASIC PACKAGE | HEALTH_CHECKUP | 4,000 | V2 |
| `HCP000298` | DGCA COMPREHENSIVE PACKAGE | HEALTH_CHECKUP | 8,400 | V2 |
| `PKGMKT0009` | Diabetes Profile 1 Year | DIAGNOSTICS | 6,999 | V3 |
| `DIAB00003` | FOCUSED DIABETES PROFILE | DIAGNOSTICS | 5,699 | V3 |
| `CRDPKG0082` | HEART CARE CLINIC | SURGICAL | 2,700 | V1 |
| `ZYHPKG0005` | MEDICAL GENETICS | SURGICAL | 500 | V1 |
| `ZHPKG000031` | POST PFT BD-PKG | SURGICAL | 500 | V1 |
| `HCP0000071` | PRE - MARITAL WELLNESS MALE | SURGICAL | 2,500 | V1 |
| `PULPKG00S1` | SLEEP APNOEA STUDY - ONE DAY STAY | DIAGNOSTICS | 12,000 | V4 |
| `PULPKG00S3` | SLEEP APNOEA STUDY - TWO DAY STAY | DIAGNOSTICS | 18,000 | V3 |
| `HCP0000073` | TEEN'S WELLNESS BOY | SURGICAL | 3,000 | V1 |
| `HCP0000074` | TEEN'S WELLNESS GIRL | SURGICAL | 4,000 | V1 |
| `HCPA16022023` | ZHAN - DGCA BASIC PACKAGE | HEALTH_CHECKUP | 3,000 | V2 |
| `HCPA20022023` | ZHAN - DGCA COMPREHENSIVE PACKAGE | HEALTH_CHECKUP | 7,250 | V2 |

* **V1 (7)** — OP-looking checkups filed under SURGICAL (probably mis-categorised). Likely KEEP once confirmed.
* **V2 (5)** — DGCA (aviation-medical) plans, a ₹100 "Camp Package": regulator/camp offerings; keep only if sold to walk-in retail patients. (`HCP0000008` pre-employment doctor package was treated as corporate under R5.)
* **V3 (6)** — multi-day or 365-day programmes (yearly diabetes plans, 2-day wellness): one basket visit can't "complete" them; decide whether the engine may recommend a programme.
* **V4 (1)** — Sleep Apnoea one-day stay: price 12,000 vs 250 of priced components — the bed/stay component has no tariff, so comparison is meaningless until fixed.

---

## 6. Data-quality problems that affect even the KEPT packages

These are not "remove" reasons but will silently break the engine unless handled.

1. **Gender code looks inverted.** In 136 of 136 packages whose name states a gender *and* whose `applicableGenderCode` is MALE/FEMALE, the code is the **opposite** of the name (e.g. `GOLD WELLNESS PACKAGE(FEMALE)` → `MALE`; `ADVANCE HEART WELLNESS - MALE` → `FEMALE`). 68 vs 68, no exceptions — systematic, not typos. Likely a mapping/semantics issue in the HIS export or fetch script. **Confirm with the HIS team before using gender as a filter**, otherwise a female patient would be offered only male packages. Another 7 packages name a gender but have `BOTH` (e.g. `SENIOR CITIZEN PROFILE - MALE`).
2. **Some packages are priced far below their parts.** Median package rate is 54% of the à-la-carte sum of its components (expected — that is the saving the engine sells). But 8 packages are under 35%: `ZYHPKG016` (900 vs 4,910), `CMP0000001` (100 vs 420), `ZYHPKG0002` (400 vs 1,500), `HCP0000011` (200 vs 745), `HCPPKG0151` (2,500 vs 8,080), `ZYHPKG0004` / `ZYHPKG0003` (500 vs 1,600), `HCP0000030` (1,100 vs 3,205). They would be recommended almost every time — confirm the rates are real, not stale promo/camp prices.
3. **Unpriced components.** 25 kept/review packages contain at least one service with no resolvable tariff (80 of 3,397 service tariffs are `NOT_PRICED`). Their à-la-carte cost is understated, so savings are overstated — resolve in the service-tariff step.
4. **Swapped fields.** `UMBALICAL HERNIA` is stored as the *code* and `GIPKG0099` as the *name* (surgical, so removed anyway).
5. **Dirty names.** Tabs and double spaces (`ADANI WILMAR >55 YEARS<TAB>MALE`, `STANDARD  WELLNESS ZHV`) — normalise whitespace before any name matching.
6. **Near-duplicates inside KEEP.** `HCP1001A0 BRONZE PACKAGE` has the same components and ₹3,200 price as `ABCHCPA04251 ABC PROCESS SOLUTIONS - BASIC HEALTH PACKAGE` (removed as corporate) — likely the generic alias of a client plan; confirm it is truly retail.
7. **Composition counts.** `componentCount` = inclusions **+ exclusions** (verified on all 600), so it must not be used as the atom count.
8. **Non-service inclusions.** Across all 600 packages there are 842 `SERVICE_GROUP`, 474 `SERVICE_TYPE` and 278 `ALL_PHARMACY` lines — *group/type/cap* links, not atomic services — but they sit mostly in the surgical packages removed above. Only 8 of the 78 KEEP/REVIEW packages contain one (12 such lines in total), so the atomizer needs a rule for them, but it is a small job.

---

## 7. Assumptions & what I could not verify

* **R5 is name-based.** Nothing in the export marks a package as corporate or restricted. Names starting with a company are an excellent signal, but the billing/commercial team should confirm the list (especially `SKH`, `EDII`, `DGCA`, `CEO PLUS`, which I treated as client / regulator / retail respectively).
* **"Expired plans" is not applied** — no end dates exist in the data.
* **Insurance plans** — only CASH tariffs were exported, so none could be identified.
* The misfiled-OP search (REVIEW V1) used name keywords and lab-heavy composition; it is *not* exhaustive. A clinician should skim the other 351 surgical rows once.
* No code in the project was changed; this analysis ran from outside the codebase.

## 8. Suggested next step (awaiting your approval)

Reproduce rules R1–R5 as a few cells in `notebooks/01_data_cleaning.ipynb` so you can see each filter's counts and verify them yourself, then export a cleaned `packages_clean` table for the atomizer. I will not do this until you say so.
