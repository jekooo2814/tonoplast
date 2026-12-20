# Stage 2 — Supplier Data Chaos & Data Quality Report

**Stage:** Stage 2 — Supplier Data Chaos and Data Quality Testing  
**Status:** `PASS` *(All 20 chaos scenarios, deterministic datasets [`seed=20261220`], independent golden truth checks, precision/recall/F1 = `1.0`, numeric parsing `18/18`, reconciliation `15/15`, and all `91/91` `pytest` tests + `mkdocs build --strict` pass).*  
**Date:** 2026-12-20  
**Target Version:** `0.3.7` (working tree atop `35e748846a6caa7199f8f1f2e39b1d625b9acc7d`)

---

## 1. Stage Objective

Independently stress-test Tonoplast against realistic messy supplier spreadsheets, multi-format numbers, contradicting catalogs, typographical drift, invalid references, and corrupted structures using deterministic seeded fixtures (`seed=20261220`) and independently calculated golden expectations (`qa/golden_results/`), ensuring the engine never fabricates values or performs unsafe automatic SKU/AP resolutions.

---

## 2. Scope

Generated and evaluated **all 20 Stage 2 scenarios** across `qa/datasets/` and `qa/golden_results/`:
1. SKU mismatches (catalog/PO contradictions, different parts sharing prefix).
2. Typographical errors (single-char drift, transposed/cycled digits `FBD6420ZZ` vs `FBD6204ZZ`, revisions).
3. Supplier-specific SKU naming (`HSR-HEL-34`, hyphen-stripped, vendor prefixes).
4. UOM mismatches (`EA`, pack conversions, negative qty coercion).
5. Ambiguous dates (`10/11/2026` under `DD/MM/YYYY`, `12-Sept-2026`, invalid `31/02/2026`).
6. Missing values (empty/NA required quantities, blank GRNs, missing ETA dates).
7. Duplicate records (duplicate ASN retransmissions `AN-DUP`, duplicate PK rows `duplicate_pk_batch.csv`).
8. Duplicate invoices (`INV-DUP-102`).
9. Invalid quantities (`"N/A"`, `"#REF!"`, non-numeric strings).
10. Negative quantities (`raw_shipped_qty = -25.0`, `wms_physical_counted_qty = -10.0`, `billed_qty = -5.0`).
11. Incorrect prices (`billed_unit_price = -25.0`, negative line amount `-600.0`).
12. Decimal separator inconsistencies (`"12,5"`, `"125,75"`, `"0,125"`).
13. Thousand separator inconsistencies (`"1,250.50"`, `"1.250,50"`, `"1.250.000,75"`, `"1,25,000.50"`, `"1 250,50"`, `"1'250.50"`, `"$1,250.50"`, `"EUR 1.250,50"`).
14. Invalid supplier references (`SUP-GHOST-999`).
15. Missing purchase orders (`PO-MISSING-404`).
16. Conflicting supplier catalogues (`SUP-CH-02` contradictory mappings for `DUAL-SKU-99`; `SUP-CH-01` vs `GLOBAL` for `SPEC-X1`).
17. Unexpected columns (`Internal Remarks`, `Inspector Initials`).
18. Different header naming conventions (Latin-1 semicolon CSV, mixed Odoo headers).
19. Mixed data types (`"00451"` string PO IDs mixed with numbers, string `"True"` booleans).
20. Corrupted spreadsheet structures (banner/title rows in `banner_multisheet.xlsx`, truncated ZIP `truncated_corrupt.xlsx`, NUL bytes `bad_quotes_nul.csv`).

---

## 3. Methodology & Artifacts

- **Deterministic Generator:** [generate_stage2_chaos.py](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/qa/generate_stage2_chaos.py) (`SEED = 20261220`)
- **Synthetic Chaos Datasets (`qa/datasets/`):**
  - `qa/datasets/chaos_workspace/*.csv` (9 relational workspace CSVs)
  - `qa/datasets/ingestion_files/`: `semicolon_eu_numbers.csv`, `banner_multisheet.xlsx`, `duplicate_pk_batch.csv`, `truncated_corrupt.xlsx`, `bad_quotes_nul.csv`
- **Independent Golden Truth (`qa/golden_results/`):**
  - `sku_matching_golden.json` (32 cases: 16 expected auto-resolutions, 16 expected safe quarantines)
  - `numeric_parsing_golden.json` (18 cases)
  - `reconciliation_golden.json` (15 independent reconciliation assertions across True ATP, ASN triage, catalog precedence/conflicts, and 3-way AP)
- **Evaluator & Regression Suite:** [evaluate_stage2.py](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/qa/evaluate_stage2.py) and [test_stage2_chaos_and_quality.py](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/tests/test_stage2_chaos_and_quality.py)

---

## 4. Standards and Techniques Used

- **Information Retrieval Classification Metrics:** Precision (`TP / (TP + FP)`), Recall (`TP / (TP + FN)`), and F1 (`2 * P * R / (P + R)`), treating safe human-review quarantines of ambiguous/wrong SKUs as **True Negatives (TN)** and unsafe automatic guesses as **False Positives (FP)**.
- **DAMA Six Data Quality Dimensions:** Completeness, Validity, Uniqueness, Consistency, Referential Integrity, Accuracy against independent golden values.
- **Equivalence Class & Dialect Testing:** Cross-locale decimal/thousand punctuation, delimited encoding variants, and malformed container fuzzing.

---

## 5. Test Cases Executed

1. `.\.venv\Scripts\python.exe qa/generate_stage2_chaos.py` -> Generated 32 SKU cases, 18 numeric cases, 9 ASN chaos rows, 6 AP invoice chaos rows, and 5 ingestion test files.
2. `.\.venv\Scripts\python.exe qa/evaluate_stage2.py` (Pre-fix baseline) -> Quantified exact failures (`Precision = 0.6154`, `Numeric = 8/18`, `4` unsafe reconciliation auto-resolutions, duplicate PK crash).
3. `.\.venv\Scripts\python.exe qa/evaluate_stage2.py` (Post-fix) -> `SKU F1 = 1.0000`, `Numeric = 18/18`, `Reconciliation = 15/15`, `0` unsafe auto-resolutions.
4. `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage2_chaos_and_quality.py` -> **4 passed, 0 failed** (`3.83s`).
5. `.\.venv\Scripts\python.exe -m pytest -v` -> **91 passed, 0 failed** (`66.78s`, 1 deprecation warning).
6. `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`0.84s`).

---

## 6. Metrics Comparison (Before vs. After Stage 2 Fixes)

### A. SKU Matching (`32` Golden Cases)

| Metric | Pre-Fix Baseline | Post-Fix Verified | Formula / Note |
| :--- | :---: | :---: | :--- |
| True Positives (`TP`) | 16 | **16** | Correct automatic SKU resolutions |
| False Positives (`FP`) | **10** | **0** | Pre-fix unsafe matches (`SKU-16`, `SKU-17`, `SKU-19`, `SKU-20`, `SKU-SEED-NEG-01..06`) |
| True Negatives (`TN`) | 6 | **16** | Correctly quarantined for human review |
| False Negatives (`FN`) | 0 | **0** | Valid SKUs wrongly dropped |
| **Precision** | `0.6154` (61.54%) | **`1.0000` (100.0%)** | `TP / (TP + FP)` |
| **Recall** | `1.0000` (100.0%) | **`1.0000` (100.0%)** | `TP / (TP + FN)` |
| **F1 Score** | `0.7619` | **`1.0000`** | `2 * P * R / (P + R)` |

### B. Numeric Parsing & Ingestion File Checks

| Check | Pre-Fix Baseline | Post-Fix Verified |
| :--- | :---: | :---: |
| `numeric_parsing_golden.json` Accuracy | `8/18` (**44.44%**) | **`18/18` (100.0%)** |
| `"12,5"` (EU comma decimal) | `125.0` *(10x error)* | **`12.5`** |
| `"1.250,50"` (EU thousand + decimal) | `1.2505` *(1000x error)* | **`1250.5`** |
| `"1.250.000,75"`, `"1 250,50"`, `"$1,250.50"`, `"EUR 1.250,50"` | `0.0` / `NaN` | **`1250000.75` / `1250.5` / `1250.5` / `1250.5`** |
| Excel leading banner rows (`banner_multisheet.xlsx`) | `0` rows (`missing_required`) | **`2` rows parsed cleanly** |
| Duplicate PK batch (`duplicate_pk_batch.csv`) | `ConstraintException` crash / `500` | **`2` rows deduplicated with warning (`200`)** |
| Invalid/Negative quantity warnings (`semicolon_eu_numbers.csv`) | No numeric warning (`False`) | **Explicit empty/NA & negative warnings (`True`)** |
| Corrupted truncated `.xlsx` upload via API | Clean `422` *(parser raised `BadZipFile`)* | **HTTP `422`** |

### C. Six Data Quality Dimensions (Measured on Chaos Feed)

| Dimension | Measured Result | Notes |
| :--- | :---: | :--- |
| **Completeness** (`qa/datasets/chaos_workspace`) | `1.0000` (raw feed baseline) | With standalone chaos files exercising missing/empty required `"N/A"` -> explicitly warned on ingest |
| **Raw Validity Ratio** (before engine quarantine) | `0.8000` (`12/15` valid ASN+Inv rows) | 3 injected corruptions (`-25.0` qty, `-5.0` qty / `-600` amt, `31/02/2026` ETA) cleanly quarantined |
| **Uniqueness** | `1` ASN dup (`AN-DUP`), `1` Invoice dup (`INV-DUP-102`), `1` duplicate PK row | All business duplicates suppressed & duplicate PKs deduplicated with warnings |
| **Consistency** | `1` conflicting active catalog pair (`DUAL-SKU-99`), `1` supplier vs `GLOBAL` override (`SPEC-X1`) | Supplier-specific overrides `GLOBAL`; contradictory catalog entries flagged `CATALOG_CONFLICT_SUSPECTED` |
| **Referential Integrity** (raw chaos feed) | `0.8667` (`13/15` valid FK hits) | Missing POs (`PO-MISSING-404`) and ghost supplier (`SUP-GHOST-999`) isolated as `UNMATCHED_PO` |
| **Accuracy vs. Golden Truth** | `1.0000` (`32/32` SKU, `18/18` Numeric, `15/15` Recon) | Verified post-fix |

### D. Reconciliation Accuracy (`15` Golden Reconciliation Assertions)

| Metric | Pre-Fix Baseline | Post-Fix Verified |
| :--- | :---: | :---: |
| Correct Discrepancy / State Detections | `11` | **`15 / 15`** |
| Missed Discrepancies | `0` *(3 AP negative/wrong-SKU rows misclassified as `SHORT_DELIVERY_VARIANCE` / `CLEAN_3WAY_MATCH`)* | **`0`** |
| Incorrect Discrepancy Alerts (False Alerts) | `0` | **`0`** |
| Incorrect Automatic Resolutions | **`4`** (`ASN-CH-02`, `ASN-CH-03`, `ASN-CH-04`, `ASN-CH-09`) | **`0`** |

---

## 7. Passed, Failed & Blocked Tests

- **Passed:** All `4/4` tests in `tests/test_stage2_chaos_and_quality.py`, `91/91` total `pytest` suite, and `mkdocs build --strict`.
- **Failed:** `0` failed after Stage 2 fixes.
- **Blocked:** `0` blocked tests.

---

## 8. Bugs Discovered & Fixes Implemented

- **`BUG-009` (P0):** Fixed international numeric/currency separator parsing via `parse_numeric_value()` (`harmonizer.py` & `loader.py`), plus required empty/NA, non-numeric, and negative quantity/price ingestion warnings (`loader.py`).
- **`BUG-010` (P1):** Eliminated 10 false-positive SKU auto-matches by requiring multi-token overlap or stronger JW alignment (`>=0.82`) in `PO_LINEAGE_FALLBACK`, calling `check_dimension_conflict()` inside catalog fuzzy search, generalizing `detect_numeric_transposition()` to any digit permutation (e.g. `6420` vs `6204`), and flagging `CATALOG_PO_MISMATCH_SUSPECTED` when catalog resolves to a different SKU than the PO line (`harmonizer.py` & `views.sql`).
- **`BUG-011` (P1):** Fixed supplier-specific vs `GLOBAL` catalog precedence, active catalog conflict detection (`CATALOG_CONFLICT_SUSPECTED` / `SKU_REVIEW_REQUIRED`), conflict-safe dictionary building in `_build_catalog_map()`/`load_supplier_catalog_cross_ref()`, and string `"True"` boolean filtering in `load_supplier_catalog_cross_ref()` (`views.sql`, `client.py`, `harmonizer.py`).
- **`BUG-012` (P1):** Added `INVALID_NEGATIVE_INVOICE` and `SKU_MISMATCH` protections to `vw_ap_three_way_reconciliation` so negative invoices and wrong-part bills compute `$0.00` approved payable and dispute the billed amount (`views.sql`).
- **`BUG-013` (P1):** Added `_PRIMARY_KEY_BY_TABLE` deduplication with warnings in `validate_and_prepare_table()`, `_promote_excel_header_if_banner()` for spreadsheets with leading banner rows (`loader.py`), NUL sanitization, DuckDB transactional rollback in `ingest_table()` (`client.py`), and HTTP `422` mapping for `DatabaseWriteError` in `server.py`.

---

## 9. Regression Testing Results

- `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage2_chaos_and_quality.py` -> **4 passed, 0 failed** (`3.83s`).
- `.\.venv\Scripts\python.exe -m pytest -v` -> **91 passed, 0 failed** (`66.78s`, 1 deprecation warning).
- `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`0.84s`).

---

## 10. Remaining Risks & Assumptions

- Single-comma three-digit numbers without decimals or multiple groups (e.g., `"1,250"`) remain inherently ambiguous across US (`1250`) and European (`1.25`) locales without per-supplier numeric format configuration; current logic treats `"0,125"` as `0.125` (decimal) and `"1,250"` as `1250.0` (US/IN thousands).
- Stages 3–10 risks (`TriageTab` live browser walkthrough, performance at 100k–1M rows, crash fault-injection, security hardening, accessibility) remain queued in `qa/RISK_REGISTER.md`.

---

## 11. Stage Exit Decision

**`PASS`** — All 20 Stage 2 supplier chaos scenarios, independent golden truth accuracy assertions (`Precision=1.0`, `Recall=1.0`, `F1=1.0`, `Numeric=18/18`, `Reconciliation=15/15`), and all `91/91` automated regression tests pass without regressions.
