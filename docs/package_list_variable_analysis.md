# package_list.json — variable-by-variable analysis

**Nothing has been deleted or changed in your data.** `master/raw/` and `data/` are untouched. "Exclude" below is only a *recommendation* for what the engine should skip; the raw rows stay as they are.

Scope yardstick (AGENTS.md): retail OP health-checkup / wellness / diagnostic packages — labs, non-radiology investigations, consultations. Not surgical/IP, not radiology-only, not restricted corporate/insurance/expired.

Counts are packages out of 600. Recommendation key: **Exclude** = recommend the engine skips it · **Review** = needs a hospital decision · **Keep** = in scope · **Info** = the value is not a filter, just a data-quality note.

---

## 1. `packageCategoryCode` (and `packageCategoryName`, which is a 1-to-1 label of it)

| Theme (value) | Count | Recommendation | Reason |
|---|---|---|---|
| HEALTH_CHECKUP (Health Checkup) | 202 | **Keep as the main pool — but not blindly** | Right category, yet 141 of the 202 are corporate/zero-price/non-retail (see `packageName`). 54 keep, 7 review |
| DIAGNOSTICS (Diagnostics) | 27 | **Keep the category, filter inside it** | 18 are radiology-only (PAN SCAN, mammogram) or procedures (biopsy, drain, transplant work-up). 4 keep, 5 review |
| MEDICAL (Medical Management) | 1 | **Keep** | `ENTPKG0017` Vertigo Package — an OP investigation bundle |
| SURGICAL (Surgical) | 358 | **Exclude** (7 to review) | Scope excludes surgical/IP. 160 are multi-day, 45 have rate 0, 58 have no components. 7 look like OP checkups wrongly filed here (e.g. `HCP0000071`, `HCPPKG0152`) |
| DAY_CARE (Day Care) | 12 | **Exclude** | IVF cycles, physiotherapy, dialysis, etc. — treatments, not checkups; 6 have no components |

## 2. `packageCode`

Code prefix tells the department/origin of the package — a useful theme.

| Theme (prefix) | Count | Recommendation | Reason |
|---|---|---|---|
| `HCP`, `HCPPKG`, `HCPA` (health-check plans) | 154 + 13 + 2 | **Mixed — filter by name** | The only family holding retail checkups (41+6 keep) but also most corporate plans (106+6 exclude) |
| `ZHCP`, `ZHCPA`, `ZHKPKG`, `ZHLOXPKG`, `ABCHCPA` (Zydus-hospital-site + client code) | 10 + 14 + 6 + 4 + 1 | **Exclude (client plans)** | Embed a client name (BPCL, RBI, Kajima, Loxim, ABC). 1 keep (`ZHCP0000137` ZHAH Liver) |
| `ZYHPKG`, `DIAB`, `BREPKG`, `PKGMKT`, `CMP` | 6 + 3 + 1 + 1 + 1 | **Keep / review** | Small OP clinic, diabetes and screening packages |
| `CTSPKG`, `MMG` | 7 + 2 | **Exclude** | Radiology-only |
| `INTPKG`, `ONCPKG`, `RNTPKG`, `HPB`, `PHYPKG`, `ZHCPKG` | 27 + 30 + 1 + 2 + 6 + 2 | **Exclude** | Interventional, oncology, radio-therapy, transplant, physiotherapy — treatments |
| `CRDPKG`, `CVTPKG`, `ENDPKG`, `ENTPKG`, `GIPKG`, `GASPKG`, `GYNPKG`, `JNTPKG`, `NEUPKG`, `NEPPKG`, `ORTPKG`, `OPTPKG`, `PLAPKG`, `SPNPKG`, `UROPKG`, `DRMPKG`, `COSPKG`, `BMTPKG`, `ARTPKG`, `LTPKG`, `COVPKG`, `OBGPKGA`, `DIAPKG`, `PPN` | ≈ 300 (plus 5 one-off codes: `ZHPKG`, `PKGHCPA`, `PKGAH`, `ONSPKG`, `UMBALICAL`) | **Exclude** | Specialty surgical/procedure families (cardiac, GI, ortho, uro, ENT, gynae…). Exceptions: `CRDPKG0028` Chest Pain Clinic, `ENDPKG0026` LFT+Fibroscan, `GYNPKG0011` Women Cancer Screening, `ENTPKG0017` Vertigo (kept) |
| `PULPKG` | 2 | **Review** | Sleep apnoea study with a stay |
| Unique-ness | 600 / 600 | **Info** | No duplicate codes. One row has code and name swapped (`UMBALICAL HERNIA` ↔ `GIPKG0099`) |

## 3. `packageName`

| Theme | Count | Recommendation | Reason |
|---|---|---|---|
| Employer / client name in the name (ITC, NSE, BPCL, Adani Wilmar, Reliance, Mizuho, RBI/Deloitte via Visit Health, AIA, GVFL, Loxim, Stovec, Suzuki, Milacron, GAIL, Powergrid, Endress+Hauser, SAIL, Meradoc…) | 142 | **Exclude** | Scope excludes restricted corporate plans; contract-priced and age/gender-banded. Name-based — billing should confirm |
| Zydus internal (pre-employment, annual check-up, staff screening, Hospira, Corporate Park) | 7 | **Exclude** | Employee plans; most are rate 0 / 0.01 |
| Generic wellness tiers (Standard / Silver / Gold / Platinum, Basic, Comprehensive, Advance) | 37 name matches (18 are client plans) | **Keep** | Retail products anyone can buy |
| Disease-focused checkups (Diabetic, Liver, Heart, Cardiac screening, Cancer profile, Hypertension) | 52 | **Keep (most)** | Retail OP packages; 31 keep, 6 review, 15 are client-specific |
| Clinic / consultation bundles (Fever, Chest Pain, Heat Stroke, Liver, Dermatology, Paediatric Neuro) | 7 | **Keep** | Consultation-based, in scope. Check their very low prices (§8) |
| Radiology words (PAN SCAN, MAMMOGRAM, USG…) | 21 | **Exclude** (19) | Radiology-only is out of scope |
| Procedure / surgery words (…ECTOMY, …PLASTY, BIOPSY, ANGIO, STENT, FISTULA, IVF, DIALYSIS, CHEMO, IMRT, LSCS…) | 133 | **Exclude** | Surgical / therapeutic |
| Physiotherapy | 5 | **Exclude** | Treatment, no components |
| Gender stated in the name | 145 | **Info — see `applicableGenderCode`** | 117 are client plans; the rest are retail gender-specific plans |
| Age band in the name (Above/Below 40, 35–45…) | 83 | **Mostly exclude** | 76 are client-banded plans; the 5 retail ones (Senior Citizen, Teen's) are kept/reviewed |
| Dirty text (tabs / double spaces) | 17 | **Info** | Clean whitespace before name matching |

## 4. `packageTypeCode` (and `packageTypeName`, 1-to-1)

| Theme | Count | Recommendation | Reason |
|---|---|---|---|
| VARIABLE | 540 | **Not a filter** | 48 keep, 478 exclude — same mix as the overall file. Priced as a base amount plus extras |
| FIXED | 60 | **Not a filter** | 11 keep, 44 exclude, 5 review. Fixed content, fixed price |

Why not a filter: both types exist inside retail checkups and inside surgical packages. Needed later only to decide whether extra services can be added to the package.

## 5. `applicableGenderCode`

| Theme | Count | Recommendation | Reason |
|---|---|---|---|
| BOTH | 435 | **Keep (no restriction)** | 7 of them name a gender yet say BOTH — inconsistent |
| MALE | 95 | **Do not use until verified** | In 68 of 68 cases where the name says FEMALE the code says MALE |
| FEMALE | 70 | **Do not use until verified** | Same inversion: name says MALE, code says FEMALE (68 of 68) |

Recommendation: the gender code appears **systematically inverted**. Don't exclude anything on it; confirm the mapping with the HIS team first, otherwise a female patient would be matched with male packages.

## 6. `multiVisitAllowed`, `applicableVisitCodes`, `allowableVisitCount`, `durationDays`

| Variable | Theme | Count | Recommendation | Reason |
|---|---|---|---|---|
| `multiVisitAllowed` | False | 523 | Keep | Single-visit packages |
| | True | 77 | **Review** | Mixed: Gold/Platinum retail plans (keep) and many client plans (exclude). Not a clean signal |
| `applicableVisitCodes` | null | 600 | **Info — ignore column** | Empty for every package |
| `allowableVisitCount` | null | 600 | **Info — ignore column** | Empty for every package |
| `durationDays` | 1 | 428 | Keep (all 59 kept packages are 1-day) | Single-day OP visit |
| | 2 – 7 | 138 | **Exclude** (3 review) | Inpatient-style stays; only 3 are OP-like (2-day wellness) |
| | 8 – 35 | 31 | **Exclude** | Inpatient/treatment courses (physio 15/30 days, IMRT 35 days) |
| | 365 | 3 | **Review** | Yearly diabetes programmes — can't be completed in one basket visit |

## 7. `effectiveFrom`, `effectiveTo`

| Theme | Count | Recommendation | Reason |
|---|---|---|---|
| `effectiveFrom` = 2020-01-01 | 600 | **Info** | One identical default date — carries no information |
| `effectiveTo` = null | 600 | **Info — cannot apply "expired" exclusion** | No package has an end date, so expiry cannot be determined from this file |

## 8. `rates` (list of one price record per package: `rate`, `advanceAmount`, `currency`, dates)

| Theme | Count | Recommendation | Reason |
|---|---|---|---|
| `currency` INR | 600 | Info | Uniform |
| `advanceAmount` 0 | 600 | Info — ignore | Uniform |
| rate 0 or 0.01 | 50 | **Exclude** | Tariff file marks these "treat as unpriced"; a free package would win every price comparison. 45 are surgical, 5 in-scope categories (`HCP0000007`, `HCP0000176`, `HCP0000076`, `ONSPKG0002`, `PKGAH001`) |
| ₹1 – 500 | 14 | **Review** | Clinic bundles and camp prices (e.g. `CMP0000001` ₹100, `HCP0000011` ₹200) — priced well under the sum of their parts; confirm they're real |
| ₹501 – 5,000 | 68 | **Keep (mostly)** | Typical retail checkups / clinics |
| ₹5,001 – 25,000 | 203 | **Mixed** | Retail Gold/Platinum plus most corporate plans |
| ₹25,001 and above | 265 | **Exclude** | Surgical/transplant/IVF packages (only 1 kept: `HCP0000033` Complete Wellness ₹55,000 → under review for multi-day) |

---

### Summary: which variables actually drive the decision

| Variable | Useful as a filter? |
|---|---|
| `packageCategoryCode` | Yes — first cut (removes 370 SURGICAL/DAY_CARE) |
| `packageCode` prefix | Yes — identifies radiology / procedure / client families |
| `packageName` | Yes — the only way to find corporate plans |
| `rates.rate` | Yes — zero / placeholder prices |
| `durationDays` | Yes — confirms IP-style packages |
| `multiVisitAllowed` | Weak |
| `packageTypeCode` | No |
| `applicableGenderCode` | No — looks inverted, verify first |
| `applicableVisitCodes`, `allowableVisitCount`, `effectiveFrom`, `effectiveTo`, `advanceAmount`, `currency` | No — constant or empty for all 600 |
