# Stage 1 — Functional Testing Report

**Stage:** Stage 1 — Functional Testing  
**Status:** `CONDITIONAL PASS` *(All 87 Python/API/engine automated tests, `tsc --noEmit`, `vite build`, and `mkdocs build --strict` pass; `TriageTab`/`ImportMapperTab` interactive React DOM behavior verified via static inspection + TypeScript/Vite build rather than automated browser tests because no JS unit/Playwright harness is configured yet).*  
**Date:** 2026-12-20  
**Target Version:** `0.3.7` (working tree atop `35e748846a6caa7199f8f1f2e39b1d625b9acc7d`)

---

## 1. Stage Objective

Independently verify functional correctness across Tonoplast's 10 core operational modules using established ISTQB black-box and white-box test design techniques, reproduce defects against independent expected calculations, implement minimal safe fixes, add permanent regression tests, and verify zero regressions across the full test and documentation suite.

---

## 2. Scope

In scope for Stage 1:
1. **Ingestion** (`src/tonoplast/ingestion/loader.py`, `src/tonoplast/api/server.py`): CSV, XLSX, XLSM, multi-sheet workbooks, empty/malformed files, duplicate headers, invalid numeric types, PDF baseline parity.
2. **Column mapping** (`auto_map_columns`, `parse_mapping_profile`, `frontend/src/tabs/ImportMapperTab.tsx`): conflicting column mappings, `table_name` vs `target_table` profile schema validation, bucket/date format state sync.
3. **SKU harmonization** (`src/tonoplast/engine/harmonizer.py`): exact match, supplier cross-reference (`SUPPLIER_SKU_CROSS_REF`), fuzzy drift guards, transposed digits, revision diffs, unknown/ambiguous SKUs.
4. **UOM harmonization** (`normalize_uom_quantity`): `BOX`, `EA`, `KG`, `MT`, `DZN`, `GROSS`, `PAIR`, `TH`, `CRATE`, synonym targets (`UNIT`), missing/zero `unit_weight_kg`.
5. **Date harmonization** (`parse_asn_date`): `DD/MM/YYYY`, `MM/DD/YYYY`, `YYYY-MM-DD`, Excel serial dates, ambiguous/invalid/missing dates.
6. **Exception management & persistence** (`TonoplastClient.ensure_data_loaded`, `approve_harmonization_override`, `TriageTab.tsx`, `/api/v1/ingest`, `/api/v1/triage/override`): CSV round-trip restart durability, atomic override validation, React form bindings.
7. **True ATP** (`vw_inventory_true_atp`): `ATP = max(0, Physical Stock - Allocated Stock - QA Hold)`, zero, negative, overallocated, and multi-warehouse/duplicate record behavior.
8. **BOM calculations** (`vw_bom_line_starvation_risk`): single/multi-level BOMs, shared components, circular BOM guard, deep recursion, `HISTORICAL_ARCHIVE` isolation.
9. **Three-way AP reconciliation** (`vw_ap_three_way_reconciliation`): non-existent `po_line_number_ref`, tolerance boundaries, duplicate invoices, quantity/rate variances, partial/missing PO & GRN.
10. **Audit ledger** (`_log_audit_event`, `get_verified_audit_ledger`): SHA-256 chain approval, rollback, tampering (modification, deletion, reordering, invalid hash), CSV persistence.

Out of scope (deferred to designated stages per prompt): bulk chaos precision/recall metrics (Stage 2), UX cognitive walkthrough & SUS (Stage 3), multi-step E2E operational scenarios (Stage 4), 100k–1M scale benchmarks (Stage 5), crash/fault-injection testing (Stage 6), security audit (`read_text` SQL, Excel formula injection — Stage 7), OS/Docker compatibility matrix (Stage 8), WCAG 2.2 AA audit (Stage 9).

---

## 3. Methodology

1. Audited implementation source code across Python engine, ingestion, FastAPI server, DuckDB SQL views, and React SPA tabs against Stage 0 baselines.
2. Authored `tests/test_stage1_functional.py` (13 black-box and white-box functional tests covering all 10 Stage 1 modules) without modifying existing tests.
3. Executed `.venv\Scripts\python.exe -m pytest -v tests/test_stage1_functional.py` before any code fixes (`6 passed, 7 failed`), proving concrete defect reproduction.
4. Diagnosed root causes for the 7 reproduced Python/SQL failures plus the 1 UI form/profile state defect (`BUG-008`, `TriageTab.tsx` / `ImportMapperTab.tsx`) spotted during Stage 0–1 code inspection.
5. Applied minimal targeted fixes across Python, SQL, FastAPI, and React sources, rebuilt `src/tonoplast/web_dist/`, and re-ran `tests/test_stage1_functional.py`, the full `pytest -v` regression suite, `npx.cmd tsc --noEmit`, `npm.cmd run build`, and `mkdocs build --strict`.

---

## 4. Standards and Techniques Used

- **Equivalence Partitioning & Boundary-Value Analysis (BVA):** Numeric edge cases, zero/negative weights and stocks, AP tolerance cutoffs, date serial bounds, and pagination/null boundaries.
- **Decision-Table Testing:** SKU resolution precedence (exact vs cross-ref vs alias vs fuzzy vs quarantine), UOM pack/weight conversion direction, AP 3-way match verdict matrix.
- **State-Transition Testing:** Persisted CSV workspace reload across simulated restart (`ensure_data_loaded()`), override approval/rollback atomicity, audit hash verification under mutation/deletion/reordering.
- **White-Box & Static Verification:** Cross-checking SQL view projections (`views.sql`) against FastAPI serialization and React component TypeScript property accesses.

---

## 5. Test Cases Executed

### Initial Run (Pre-Fix Reproduction)
- Command: `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage1_functional.py`
- Result: **6 passed, 7 failed** (13 collected).

### Post-Fix Verification Commands
1. Frontend TypeScript & Vite production build (`src/tonoplast/web_dist/`):
   - Command: `cd frontend; npx.cmd tsc --noEmit; if ($LASTEXITCODE -eq 0) { npm.cmd run build }`
   - Result: Exited `0` (`vite v6.4.6`, `1643 modules transformed`, built in `9.27s`).
2. Stage 1 Functional Suite:
   - Command: `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage1_functional.py`
   - Result: **13 passed, 0 failed** (`5.40s`).
3. Full Automated Regression Suite:
   - Command: `.\.venv\Scripts\python.exe -m pytest -v`
   - Result: **87 passed, 0 failed** (1 warning: Starlette `TestClient` `httpx` deprecation warning) in `65.08s`.
4. Strict Documentation Build:
   - Command: `.\.venv\Scripts\python.exe -m mkdocs build --strict`
   - Result: Exited `0` (built in `1.33s`).

---

## 6. Passed Tests

All **13/13** new tests in `tests/test_stage1_functional.py` and **74/74** pre-existing tests (`87/87` total) passed after the final edits:
- `test_s1_ingestion_xlsm_empty_and_malformed_inputs` — PASSED
- `test_s1_ingestion_duplicate_headers_and_invalid_numeric_types` — PASSED
- `test_s1_api_ingest_multisheet_workbook_picks_matching_sheet_without_explicit_sheet` — PASSED *(initially FAILED)*
- `test_s1_column_mapping_conflicts_and_profile_target_table_validation` — PASSED *(initially FAILED)*
- `test_s1_sku_harmonization_decision_table` — PASSED
- `test_s1_uom_harmonization_conversions_and_synonym_targets` — PASSED *(initially FAILED)*
- `test_s1_date_harmonization_bva_and_edge_cases` — PASSED
- `test_s1_persistent_workspace_restart_preserves_empty_dates_and_leading_zeros` — PASSED *(initially FAILED)*
- `test_s1_override_failure_is_atomic_and_returns_400_for_invalid_date` — PASSED *(initially FAILED)*
- `test_s1_true_atp_edge_cases` — PASSED
- `test_s1_bom_circular_deep_and_historical_archive_isolation` — PASSED *(initially FAILED)*
- `test_s1_ap_nonexistent_po_line_and_tolerance_boundaries` — PASSED *(initially FAILED)*
- `test_s1_audit_ledger_tamper_delete_reorder_and_invalid_hash` — PASSED

---

## 7. Failed Tests

- **Initial pre-fix run:** 7 failures in `tests/test_stage1_functional.py` corresponding to `BUG-001` through `BUG-007`.
- **Post-fix final verification:** **0 failed tests** across `tests/` (`87 passed`).

---

## 8. Blocked Tests

- **Interactive React UI DOM Execution (`BUG-008` runtime click-through):** Live automated browser/component DOM testing of `TriageTab.tsx` override input binding and `ImportMapperTab.tsx` sheet/table switching was not executed post-edit because neither Vitest/React Testing Library nor Playwright is installed in `.venv` or `frontend/package.json`. Static TypeScript compilation (`tsc --noEmit`), Vite bundle generation (`npm.cmd run build`), and FastAPI static bundle serving (`test_spa_dist_and_static_assets_served`) all passed. Live browser walkthrough of the updated UI is queued for Stage 3 / Stage 4.

---

## 9. Bugs Discovered

| Bug ID | Severity | Module | Short Title | Status |
| :--- | :---: | :--- | :--- | :--- |
| `BUG-001` | P1 | API Ingestion (`server.py`) | Multi-sheet upload without `sheet_name` commits sheet `0` instead of matching sheet | Fixed & Verified |
| `BUG-002` | P2 | Column Mapping (`loader.py`, `ImportMapperTab.tsx`) | `parse_mapping_profile()` ignores `target_table`; UI/backend key mismatch & stale UI state | Fixed & Verified *(backend)* / Built *(UI)* |
| `BUG-003` | P1 | UOM Harmonization (`harmonizer.py`) | Target UOM synonym (`UNIT` -> `EA`) ignored; missing weight returns raw qty instead of `0.0` | Fixed & Verified |
| `BUG-004` | P0 | Workspace Persistence (`client.py`) | Restart CSV reload turns `""` into `NaN` (breaks `NOT NULL` dates), strips leading zeros, corrupts audit reload | Fixed & Verified |
| `BUG-005` | P1 | Exception Overrides (`client.py`, `server.py`) | Non-atomic override mutates memory/CSVs/audit before DB write; API returns `403` on bad input | Fixed & Verified |
| `BUG-006` | P1 | BOM Starvation SQL (`views.sql`) | `vw_bom_line_starvation_risk` counts `HISTORICAL_ARCHIVE` ASN qty as live inbound supply | Fixed & Verified |
| `BUG-007` | P1 | 3-Way AP SQL (`views.sql`) | Non-existent `po_line_number_ref` on valid `po_number` evaluates as `CLEAN_3WAY_MATCH` | Fixed & Verified |
| `BUG-008` | P1 | Cockpit UI (`TriageTab.tsx`) | Triage override form reads non-existent column names (`po_internal_part_num`, `normalized_uom`, `normalized_eta_date`) & snaps cleared inputs back | Fixed & Rebuilt *(interactive UI pending Stage 3)* |

Full defect records are maintained in [BUG_REGISTER.md](BUG_REGISTER.md).

---

## 10. Challenges Encountered

1. Windows PowerShell execution policy blocks `.ps1` npm/npx shims (`npx`, `npm`), requiring `npx.cmd` and `npm.cmd`.
2. Global Python lacked `openpyxl` and test packages; all verification used `.venv\Scripts\python.exe`.
3. `frontend/` has no configured automated UI/component test runner, limiting `BUG-008` post-edit proof to TypeScript compilation, Vite bundling into `src/tonoplast/web_dist/`, and `test_spa_dist_and_static_assets_served`.

---

## 11. Root Cause Analysis

- **`BUG-001`:** `/api/v1/ingest/preview` selected a sheet heuristically matching `table_key`, whereas `/api/v1/ingest` defaulted to reading sheet `0` when `sheet_name` was omitted.
- **`BUG-002`:** `parse_mapping_profile()` only checked `"table_name"` and ignored `"target_table"`, while `ImportMapperTab.tsx` did not sync `bucketMode`/`dateFormat` from preview responses and reset/kept profile JSON asymmetrically on table vs sheet switches.
- **`BUG-003`:** `normalize_uom_quantity()` canonicalized source UOMs before `DZN`/`GROSS`/`PAIR`/`TH` branches, but checked raw `tgt == "EA"` rather than `tgt_canon`, and skipped returning `0.0` when weight conversion lacked positive `unit_weight_kg`.
- **`BUG-004`:** `ensure_data_loaded()` reloaded persisted CSVs with default `pd.read_csv()` type inference, turning empty string dates (`""`) into `NaN` (failing DuckDB `NOT NULL` schema checks on `ASN_LINES_RAW`), stripping leading zeros on string identifiers, and mis-typing nullable columns.
- **`BUG-005`:** `approve_harmonization_override()` appended to `self.tables` and wrote CSVs / `AUDIT_LOG_LEDGER` before executing DuckDB `INSERT OR REPLACE`, leaving partial mutations behind if date casting or DB constraints failed; `/api/v1/triage/override` caught exceptions overly broadly as `403`.
- **`BUG-006`:** `vw_bom_line_starvation_risk` CTE `asn_line_agg` aggregated ASN quantities without excluding `legacy_etl_status = 'HISTORICAL_ARCHIVE'`.
- **`BUG-007`:** `vw_ap_three_way_reconciliation` used header-level `po_exists` rather than line-level `po_line_matched` inside `inv_capacity`, `inv_variances`, and final status selection.
- **`BUG-008`:** `TriageTab.tsx` referenced outdated field names (`po_internal_part_num`, `normalized_uom`, `po_ordered_uom`, `normalized_eta_date`) not projected by `vw_triage_dispatch_queue`, and used fallback `value={state || default}` expressions that prevented clearing inputs.

---

## 12. Fixes Implemented

- `src/tonoplast/api/server.py`: `ingest_file()` resolves `_pick_default_sheet(sheets, table_key)` when `sheet_name` is omitted; `approve_override()` returns HTTP `422` on `ValueError` and `403`/`500` on `DatabaseWriteError`.
- `src/tonoplast/ingestion/loader.py`: `parse_mapping_profile()` checks `data.get("table_name") or data.get("target_table") or target_table`.
- `src/tonoplast/engine/harmonizer.py`: `normalize_uom_quantity()` maps `tgt_canon = UOM_SYNONYM_MAP.get(tgt, tgt)` before pack/count conversions and returns `0.0` for `MT`/`KG <-> EA` when `unit_weight_kg <= 0` or `None`.
- `src/tonoplast/engine/client.py`: Added typed `_CSV_*_COLS` schemas and `_read_persisted_csv()` (`dtype=str, keep_default_na=False`) inside `ensure_data_loaded()`; updated `approve_harmonization_override()` to validate ISO dates (`date.fromisoformat`) and finite non-negative `normalized_qty`, execute DuckDB `INSERT OR REPLACE` first, and only then update `self.tables`, CSVs, and `_log_audit_event()`.
- `src/tonoplast/engine/views.sql`: Added `AND COALESCE(legacy_etl_status, '') != 'HISTORICAL_ARCHIVE'` in `vw_bom_line_starvation_risk` (`asn_line_agg`); changed `po_exists` to `po_line_matched` across `inv_capacity`, `inv_variances`, and final projection in `vw_ap_three_way_reconciliation`.
- `frontend/src/tabs/TriageTab.tsx` & `src/tonoplast/web_dist/`: Fixed `applyRowToForm` + `useEffect` (`activeRowId`) to bind `resolved_part_num`/`internal_part_num`, `harmonized_shipped_qty ?? raw_shipped_qty`, `canonical_uom`, and `harmonized_eta_date`, removed `||` snap-back bindings, updated matrix ETA cell to `activeRow.harmonized_eta_date`, and rebuilt production bundle (`src/tonoplast/web_dist/`).
- `frontend/src/tabs/ImportMapperTab.tsx`: Synced `bucketMode`/`dateFormat` from preview when `mappingJson` is passed, emitted `table_name: selectedTable`, cleared `profileJson` on table switch, and preserved `profileJson` on Excel sheet switch.
- `tests/test_stage1_functional.py`: Added 13 regression tests across all 10 modules.

---

## 13. Regression Testing Results

- `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage1_functional.py` -> **13 passed, 0 failed** (`5.40s`).
- `.\.venv\Scripts\python.exe -m pytest -v` -> **87 passed, 0 failed** (`65.08s`, 1 deprecation warning).
- `cd frontend; npx.cmd tsc --noEmit; if ($LASTEXITCODE -eq 0) { npm.cmd run build }` -> exit `0` (`src/tonoplast/web_dist/` updated cleanly).
- `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`1.33s`).

---

## 14. Remaining Risks

- No automated React component or Playwright end-to-end test executed post-edit against `TriageTab.tsx` / `ImportMapperTab.tsx` (`BUG-008` runtime UX deferred to Stage 3/4 browser verification).
- Out-of-stage risks cataloged in `qa/RISK_REGISTER.md` remain active pending their assigned stages (`RSK-04` `/api/v1/sql/query` external file reads, `RSK-08` Excel formula injection, performance at 100k–1M rows, concurrent API stress).

---

## 15. Stage Exit Decision

**`CONDITIONAL PASS`** — All Python engine, ingestion, DuckDB SQL, and REST API Stage 1 functional exit criteria are met (`87/87` tests passing, `mkdocs --strict` clean, `tsc` and `vite build` clean). Status is marked `CONDITIONAL PASS` solely because `BUG-008`'s live React DOM click-through has not yet been tested in an interactive browser/DOM runner (only static TypeScript checking, production bundling, and SPA static serving passed), and Stage 2–10 risks remain open per stage plan.
