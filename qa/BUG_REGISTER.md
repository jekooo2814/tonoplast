# Tonoplast Bug Register

**Last Updated:** 2026-12-20 (Stages 0–10 Completed; All 37 Defects Closed)  
**Protocol:** Formal `BUG-###` entries are logged as each stage executes reproduction, root-cause isolation, fix, and regression verification.

| Bug ID | Severity | Module | Title | Status | Stage Found |
| :--- | :---: | :--- | :--- | :--- | :---: |
| `BUG-001` | P1 | `src/tonoplast/api/server.py` | Multi-sheet XLSX ingest without `sheet_name` commits sheet `0` instead of matched sheet | Closed (Fixed & Verified) | Stage 1 |
| `BUG-002` | P2 | `src/tonoplast/ingestion/loader.py`, `frontend/src/tabs/ImportMapperTab.tsx` | `parse_mapping_profile()` ignores `target_table`; UI/backend profile key mismatch & stale state | Closed (Backend Verified; UI Rebuilt) | Stage 1 |
| `BUG-003` | P1 | `src/tonoplast/engine/harmonizer.py` | Target UOM synonym (`UNIT` -> `EA`) not canonicalized; missing `unit_weight_kg` returns raw qty | Closed (Fixed & Verified) | Stage 1 |
| `BUG-004` | P0 | `src/tonoplast/engine/client.py` | Persistent CSV restart reload turns `""` into `NaN` (`NOT NULL` crash), strips leading zeros, corrupts audit reload | Closed (Fixed & Verified) | Stage 1 |
| `BUG-005` | P1 | `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py` | Non-atomic override mutates memory/CSVs/audit before DB write; invalid date returns `403` | Closed (Fixed & Verified) | Stage 1 |
| `BUG-006` | P1 | `src/tonoplast/engine/views.sql` | `vw_bom_line_starvation_risk` counts `HISTORICAL_ARCHIVE` ASN lines as active inbound supply | Closed (Fixed & Verified) | Stage 1 |
| `BUG-007` | P1 | `src/tonoplast/engine/views.sql` | Non-existent `po_line_number_ref` on valid `po_number` evaluates as `CLEAN_3WAY_MATCH` | Closed (Fixed & Verified) | Stage 1 |
| `BUG-008` | P1 | `frontend/src/tabs/TriageTab.tsx` | Triage override form reads non-existent column names and snaps cleared inputs back | Closed (Verified in Live Browser) | Stage 1 |
| `BUG-009` | P0 | `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/ingestion/loader.py` | Naive comma stripping corrupts EU decimal/thousand/currency numbers (10x–1000x errors); silent numeric coercion | Closed (Fixed & Verified) | Stage 2 |
| `BUG-010` | P1 | `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/views.sql` | False-positive SKU matches on single shared prefix token, catalog/PO contradiction, and transposed catalog fuzzy lookup | Closed (Fixed & Verified) | Stage 2 |
| `BUG-011` | P1 | `src/tonoplast/engine/views.sql`, `src/tonoplast/engine/client.py`, `src/tonoplast/engine/harmonizer.py` | Conflicting supplier catalogs resolved via `MIN()`, overriding supplier-specific rows with `GLOBAL`, cross-supplier map overwrite, string bool `"True"` dropped | Closed (Fixed & Verified) | Stage 2 |
| `BUG-012` | P1 | `src/tonoplast/engine/views.sql` | 3-Way AP view passes wrong-SKU invoices and misclassifies negative-qty/negative-amount invoices | Closed (Fixed & Verified) | Stage 2 |
| `BUG-013` | P1 | `src/tonoplast/ingestion/loader.py`, `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py` | Duplicate PKs crash `ingest_table()` atomicity/`500`; Excel banner rows miss auto-mapping; NUL bytes unsanitized | Closed (Fixed & Verified) | Stage 2 |
| `BUG-014` | P1 | `frontend/src/App.tsx`, `frontend/src/components/ConfirmModal.tsx` | Single-click destructive actions (`Clear Workspace Tables`, `Reset Manual Approvals`, overwriting `Load Demo`) execute without confirmation | Closed (Verified in Live Browser) | Stage 3 |
| `BUG-015` | P2 | `frontend/src/App.tsx`, `StatusBar.tsx`, `TriageTab.tsx`, `SimulatorTab.tsx` | Missing initial loading states, green styling on API errors, silent `SimulatorTab` error swallow, unguarded `Revert`, version flash | Closed (Verified in Live Browser) | Stage 3 |
| `BUG-016` | P2 | `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, `ImportMapperTab.tsx` | Missing Stage 2 AP labels, silent `200`-row ATP truncation count, cryptic bucket names, stale profile/option preview | Closed (Fixed & Rebuilt) | Stage 3 |
| `BUG-017` | P1 | `frontend/src/tabs/TriageTab.tsx` | Clicking `Approve & Log` with default row selection jumps Detail inspector to adjacent row on re-sort; no grid `Signed` indicator | Closed (Verified in Live Browser) | Stage 3 |
| `BUG-018` | P1 | `src/tonoplast/engine/client.py`, `frontend/src/tabs/SimulatorTab.tsx` | Concurrent `/api/v1/simulate` preset clicks fail with HTTP `500` because `compute_simulation_marts()` wrote `SIMULATION_PARAMETERS` outside `_DUCKDB_LOCK` | Closed (Verified in Pytest & Live Browser) | Stage 3 |
| `BUG-019` | P1 | `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/client.py` | `resolve_supplier_sku()` rebuilds catalog n-gram inverted index on every non-exact ASN row inside DuckDB UDF calls | Closed (Fixed & Verified) | Stage 5 |
| `BUG-020` | P1 | `src/tonoplast/ingestion/loader.py` | Scalar `pd.to_datetime()` loop and triple numeric pass in `loader.py` cause 30s+ ingest stalls at 100k+ rows | Closed (Fixed & Verified) | Stage 5 |
| `BUG-021` | P2 | `src/tonoplast/engine/client.py`, `src/tonoplast/engine/views.sql` | Redundant `vw_exposure_summary` full pipeline re-evaluation and unconditional Python UDF calls on clean UOM/ISO dates | Closed (Fixed & Verified) | Stage 5 |
| `BUG-022` | P1 | `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/client.py` | Uncompiled regexes, eager dimension scans, and uncached `_udf_resolve_sku` calls degrade large batch reconciliation | Closed (Fixed & Verified) | Stage 5 |
| `BUG-023` | P1 | `src/tonoplast/engine/client.py` | Non-atomic CSV persistence & missing DuckDB rollback in `ingest_table()` during disk-full (`ENOSPC`) / mid-write errors | Closed (Fixed & Verified) | Stage 6 |
| `BUG-024` | P1 | `src/tonoplast/engine/client.py` | `approve_harmonization_override()` & `_log_audit_event()` write DB/CSV override before audit verification outside a shared transaction | Closed (Fixed & Verified) | Stage 6 |
| `BUG-025` | P1 | `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py` | `revert_planner_override()` and `reset_planner_overrides()` wipe memory/CSV before DuckDB `DELETE`; `server.py` lacks revert/reset/export error handlers | Closed (Fixed & Verified) | Stage 6 |
| `BUG-026` | P1 | `src/tonoplast/engine/client.py` | Corrupted on-disk `.duckdb` file permanently bricks workspace bootstrap even when workspace CSVs are intact | Closed (Fixed & Verified) | Stage 6 |
| `BUG-027` | P2 | `src/tonoplast/engine/client.py`, `src/tonoplast/desktop/workspaces.py` | `_log_audit_event()` sequence collides on `event_id` after row-0 ledger deletion tamper (+ non-atomic metadata writes) | Closed (Fixed & Verified) | Stage 6 |
| `BUG-028` | P0 | `src/tonoplast/engine/client.py` | Exported `.xlsx` reconciliation workbooks permit Excel Formula / CSV Injection (`=`, `+`, `-`, `@`, `\t`, `\r`) | Closed (Fixed & Verified) | Stage 7 |
| `BUG-029` | P0 | `src/tonoplast/api/server.py`, `src/tonoplast/engine/client.py` | `/api/v1/sql/query` permits arbitrary local file read (`read_text`/`read_csv`/`glob`), secrets disclosure, and multi-statement SQL stacking | Closed (Fixed & Verified) | Stage 7 |
| `BUG-030` | P1 | `src/tonoplast/ingestion/loader.py` | `.xlsx`/`.xlsm` uploads lack ZIP decompression bomb and XML `<!ENTITY` safety validation prior to `openpyxl` load | Closed (Fixed & Verified) | Stage 7 |
| `BUG-031` | P2 | `src/tonoplast/engine/client.py` | Unvalidated `schema` identifier parameter allows unsafe DuckDB SQL interpolation via `TONOPLAST_SCHEMA` | Closed (Fixed & Verified) | Stage 7 |
| `BUG-032` | P1 | `src/tonoplast/ingestion/loader.py` | CSV/TSV fallback reader silently corrupts UTF-16 LE/BE (BOM and BOM-less) Excel/SAP Unicode exports via `latin-1` | Closed (Fixed & Verified) | Stage 8 |
| `BUG-033` | P2 | `src/tonoplast/engine/client.py` | High-core-count default DuckDB thread pools hit `OutOfMemoryException` under `128 MB` low-memory caps without env configuration | Closed (Fixed & Verified) | Stage 8 |
| `BUG-034` | P1 | `frontend/src/index.css`, `CommandPalette.tsx`, tabs & components | Missing global `:focus-visible` indicator and `focus:outline-none` focus suppression across SPA inputs and CommandPalette | Closed (Verified in Live Browser) | Stage 9 |
| `BUG-035` | P1 | `TriageTab.tsx`, `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, `AuditSqlTab.tsx`, `ExplorerPane.tsx` | Clickable Queue/AP table rows, BOM group rows, and Explorer view items inoperable by keyboard and missing `scope="col"` / `aria-selected` | Closed (Verified in Live Browser) | Stage 9 |
| `BUG-036` | P1 | `ConfirmModal.tsx`, `CommandPalette.tsx`, `ActivityRail.tsx`, `ExplorerPane.tsx`, `TopCommandBar.tsx`, `StatusBar.tsx`, `App.tsx`, tabs | Modal dialog focus trap/restoration gaps, unlabeled icon/search/select controls, missing `role="alert"`, and low muted contrast | Closed (Verified in Live Browser) | Stage 9 |
| `BUG-037` | P2 | `TriageTab.tsx`, `ApReconciliationTab.tsx` | Fixed side-by-side Detail inspector drawer cramps grid columns under 200% zoom or narrow `<1024px` viewports | Closed (Verified in Live Browser) | Stage 9 |

---

## Defect Details

### BUG-001
- **Title:** Multi-sheet XLSX ingest without `sheet_name` commits sheet `0` instead of matched sheet
- **Severity:** P1
- **Affected module:** `src/tonoplast/api/server.py` (`ingest_file`)
- **Reproduction steps:** Upload a multi-sheet `.xlsx` where sheet `0` is `00_UPLOAD_GUIDE` and sheet `1` is `ITEM_MASTER` to `/api/v1/ingest` without specifying `sheet_name`.
- **Input dataset:** Synthetic multi-sheet workbook created in `test_s1_api_ingest_multisheet_workbook_picks_matching_sheet_without_explicit_sheet`.
- **Expected result:** `ingest_file()` selects the sheet matching `table_key` (`ITEM_MASTER`), consistent with `/api/v1/ingest/preview`.
- **Actual result:** API returned HTTP `422 Missing required columns` because commit loaded sheet `0` (`00_UPLOAD_GUIDE`).
- **Root cause:** `ingest_file()` lacked fallback call to `_pick_default_sheet(sheets, table_key)` when `sheet_name` was omitted.
- **Business impact:** Multi-sheet ERP exports fail to upload even after preview auto-detects the correct sheet.
- **Technical impact:** Preview and commit ingestion endpoints diverged in sheet selection behavior.
- **Proposed fix:** Resolve `_pick_default_sheet(sheets, table_key)` in `ingest_file()` when `sheet_name` is `None`.
- **Files changed:** `src/tonoplast/api/server.py`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_api_ingest_multisheet_workbook_picks_matching_sheet_without_explicit_sheet`
- **Retest result:** PASSED (`pytest -v`, 87/87)
- **Status:** Closed

### BUG-002
- **Title:** `parse_mapping_profile()` ignores `target_table`; UI/backend profile key mismatch & stale state
- **Severity:** P2
- **Affected module:** `src/tonoplast/ingestion/loader.py` (`parse_mapping_profile`), `frontend/src/tabs/ImportMapperTab.tsx`
- **Reproduction steps:** Pass a JSON mapping profile with `"target_table"` targeting a mismatched table to `parse_mapping_profile()`.
- **Input dataset:** Mismatched JSON profile in `test_s1_column_mapping_conflicts_and_profile_target_table_validation`.
- **Expected result:** Raises `ValueError` when profile `target_table` mismatches requested table; UI emits `table_name`, syncs `bucketMode`/`dateFormat` from preview, clears `profileJson` on table change, and preserves `profileJson` on sheet change.
- **Actual result:** `parse_mapping_profile()` did not raise `ValueError`; UI did not sync `bucketMode`/`dateFormat` or handle sheet/table state consistently.
- **Root cause:** `parse_mapping_profile()` only read `"table_name"` and ignored `"target_table"`; `ImportMapperTab.tsx` lacked state synchronization hooks.
- **Business impact:** Saved mapping profiles for the wrong table could silently pass validation or misconfigure bucket/date options in the UI.
- **Technical impact:** Contract drift between UI/external mapping JSON profiles and backend validator.
- **Proposed fix:** Read `data.get("table_name") or data.get("target_table") or target_table` in `parse_mapping_profile()`; align `ImportMapperTab.tsx` state and rebuild `web_dist`.
- **Files changed:** `src/tonoplast/ingestion/loader.py`, `frontend/src/tabs/ImportMapperTab.tsx`, `src/tonoplast/web_dist/*`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_column_mapping_conflicts_and_profile_target_table_validation`
- **Retest result:** Backend PASSED (`pytest -v`), Frontend `tsc --noEmit` & `vite build` exit `0`
- **Status:** Closed (Backend Verified; UI Rebuilt)

### BUG-003
- **Title:** Target UOM synonym (`UNIT` -> `EA`) not canonicalized; missing `unit_weight_kg` returns raw qty
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/harmonizer.py` (`normalize_uom_quantity`)
- **Reproduction steps:** Call `normalize_uom_quantity(1.0, 'DZN', 'UNIT')` or convert `MT`/`KG <-> EA` with `unit_weight_kg=None`/`<=0`.
- **Input dataset:** Boundary/decision cases in `test_s1_uom_harmonization_conversions_and_synonym_targets`.
- **Expected result:** `DZN -> UNIT` returns `12.0`; weight-to-count with missing/non-positive `unit_weight_kg` returns `0.0` (never fabricates conversion).
- **Actual result:** Returned `1.0` for `DZN -> UNIT`, and raw input quantity for unconvertible `MT/KG <-> EA`.
- **Root cause:** `tgt` was not mapped through `UOM_SYNONYM_MAP` prior to `DZN`/`GROSS`/`PAIR`/`TH` checks, and missing-weight branches returned unscaled qty.
- **Business impact:** 12x undercounting/overcounting on supplier lines using `UNIT` instead of `EA`, or raw weight masquerading as piece counts.
- **Technical impact:** Violates deterministic-edge reconciliation invariant in `AGENTS.md`.
- **Proposed fix:** Normalize `tgt_canon = UOM_SYNONYM_MAP.get(tgt, tgt)` before pack/count logic and return `0.0` when `unit_weight_kg` is missing/`<= 0`.
- **Files changed:** `src/tonoplast/engine/harmonizer.py`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_uom_harmonization_conversions_and_synonym_targets`
- **Retest result:** PASSED (`pytest -v`)
- **Status:** Closed

### BUG-004
- **Title:** Persistent CSV restart reload turns `""` into `NaN` (`NOT NULL` crash), strips leading zeros, corrupts audit reload
- **Severity:** P0
- **Affected module:** `src/tonoplast/engine/client.py` (`ensure_data_loaded`, `_read_persisted_csv`)
- **Reproduction steps:** Persist workspace tables containing empty date strings `""` in `ASN_LINES_RAW`, leading-zero SKU/PO codes (`"00123"`), nullable GRN fields, and `AUDIT_LOG_LEDGER` entries to CSVs, then initialize a fresh `TonoplastClient` over that `data_dir`.
- **Input dataset:** Persisted workspace fixture in `test_s1_persistent_workspace_restart_preserves_empty_dates_and_leading_zeros`.
- **Expected result:** Workspace restarts cleanly with `""` preserved, leading zeros intact, nullable fields handled, and valid audit ledger hashes intact.
- **Actual result:** Crashed with `DatabaseBootstrapError: NOT NULL constraint failed: ASN_LINES_RAW.raw_shipment_date`.
- **Root cause:** `ensure_data_loaded()` read CSVs via unconfigured `pd.read_csv()`, causing pandas NA inference (`"" -> NaN`) and numeric coercion (`"00123" -> 123`).
- **Business impact:** Users restarting Tonoplast on saved local workspaces suffer startup failure or silent ID corruption and broken SHA-256 ledger verification.
- **Technical impact:** Persistence layer did not preserve DuckDB DDL string/nullable guarantees across CSV round-trips.
- **Proposed fix:** Introduce typed `_CSV_*_COLS` maps and `_read_persisted_csv()` (`dtype=str, keep_default_na=False` + selective numeric coercion for numeric/nullable columns) in `ensure_data_loaded()`.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_persistent_workspace_restart_preserves_empty_dates_and_leading_zeros`
- **Retest result:** PASSED (`pytest -v`)
- **Status:** Closed

### BUG-005
- **Title:** Non-atomic override mutates memory/CSVs/audit before DB write; invalid date returns `403`
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/client.py` (`approve_harmonization_override`), `src/tonoplast/api/server.py` (`approve_override`)
- **Reproduction steps:** Submit an invalid date or negative quantity to `approve_harmonization_override()` / `/api/v1/triage/override`.
- **Input dataset:** Invalid date override payload in `test_s1_override_failure_is_atomic_and_returns_400_for_invalid_date`.
- **Expected result:** Rejects invalid date/quantity atomically (`422` at HTTP boundary), leaving DuckDB tables, `self.tables`, CSVs, and `AUDIT_LOG_LEDGER` untouched.
- **Actual result:** API returned `403 Forbidden` and left mutated `AUDIT_LOG_LEDGER` / CSV state on disk.
- **Root cause:** In-memory/CSV/audit mutations occurred prior to DuckDB `CAST` / `INSERT OR REPLACE`, and `approve_override()` mapped all errors to `403`.
- **Business impact:** Failed override attempts leave forged/orphaned audit log rows and inconsistent UI/DB state.
- **Technical impact:** Violates override transactional atomicity and HTTP error semantics.
- **Proposed fix:** Validate ISO date (`date.fromisoformat`) and finite `>= 0.0` qty up front, run DuckDB `INSERT OR REPLACE` first, and map `ValueError` -> `422` and `DatabaseWriteError` -> `403`/`500` in `server.py`.
- **Files changed:** `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_override_failure_is_atomic_and_returns_400_for_invalid_date`
- **Retest result:** PASSED (`pytest -v`)
- **Status:** Closed

### BUG-006
- **Title:** `vw_bom_line_starvation_risk` counts `HISTORICAL_ARCHIVE` ASN lines as active inbound supply
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/views.sql` (`vw_bom_line_starvation_risk`)
- **Reproduction steps:** Compute BOM starvation risk with an ASN marked `legacy_etl_status = 'HISTORICAL_ARCHIVE'` for a short component.
- **Input dataset:** Component with `HISTORICAL_ARCHIVE` ASN (`qty=10.0`) in `test_s1_bom_circular_deep_and_historical_archive_isolation`.
- **Expected result:** `harmonized_inbound_qty == 0.0`; archived lines never cover active BOM demand.
- **Actual result:** `harmonized_inbound_qty == 10.0`.
- **Root cause:** `asn_line_agg` CTE in `vw_bom_line_starvation_risk` lacked `AND COALESCE(legacy_etl_status, '') != 'HISTORICAL_ARCHIVE'`.
- **Business impact:** False green BOM readiness by counting historical/archived shipments as incoming inventory.
- **Technical impact:** Discrepancy between `vw_triage_dispatch_queue` filtering and `vw_bom_line_starvation_risk`.
- **Proposed fix:** Filter `AND COALESCE(legacy_etl_status, '') != 'HISTORICAL_ARCHIVE'` inside `asn_line_agg`.
- **Files changed:** `src/tonoplast/engine/views.sql`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_bom_circular_deep_and_historical_archive_isolation`
- **Retest result:** PASSED (`pytest -v`)
- **Status:** Closed

### BUG-007
- **Title:** Non-existent `po_line_number_ref` on valid `po_number` evaluates as `CLEAN_3WAY_MATCH`
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/views.sql` (`vw_ap_three_way_reconciliation`)
- **Reproduction steps:** Ingest an invoice line pointing to an existing `po_number` (`PO-001`) but a non-existent `po_line_number_ref = 99`.
- **Input dataset:** `IL-BADLINE` in `test_s1_ap_nonexistent_po_line_and_tolerance_boundaries`.
- **Expected result:** Verdict `UNMATCHED_PO` (block AP payout when referenced PO line does not exist).
- **Actual result:** Verdict `CLEAN_3WAY_MATCH`.
- **Root cause:** `inv_capacity`, `inv_variances`, and final `SELECT` checked header flag `po_exists` rather than `po_line_matched`.
- **Business impact:** Rogue or typoed invoice lines referencing closed/valid PO headers could auto-pass 3-way AP matching.
- **Technical impact:** Line-level FK match was evaluated but overridden by header-level `po_exists`.
- **Proposed fix:** Switch `inv_capacity`, `inv_variances`, and final `SELECT` to evaluate `po_line_matched`.
- **Files changed:** `src/tonoplast/engine/views.sql`
- **Regression test added:** `tests/test_stage1_functional.py::test_s1_ap_nonexistent_po_line_and_tolerance_boundaries`
- **Retest result:** PASSED (`pytest -v`)
- **Status:** Closed

### BUG-008
- **Title:** Triage override form reads non-existent column names and snaps cleared inputs back
- **Severity:** P1
- **Affected module:** `frontend/src/tabs/TriageTab.tsx`
- **Reproduction steps:** Inspect `vw_triage_dispatch_queue` column names vs `TriageTab.tsx` detail/override form bindings and edit/clear an input box in the SHA-256 Planner Override drawer.
- **Input dataset:** Live `vw_triage_dispatch_queue` row schema.
- **Expected result:** Populates form fields from `resolved_part_num`/`internal_part_num`, `harmonized_shipped_qty ?? raw_shipped_qty`, `canonical_uom`, `harmonized_eta_date`; allows editing/clearing inputs without snapping back.
- **Actual result:** Read missing properties (`po_internal_part_num`, `normalized_uom`, `po_ordered_uom`, `normalized_eta_date`) and snapped cleared fields back via `||` fallbacks.
- **Root cause:** Frontend component properties drifted from DuckDB SQL view column names and controlled inputs used `value={x || y}`.
- **Business impact:** Procurement operators reviewing flagged exceptions could see stale/blank override values and struggle to edit fields before signing overrides.
- **Technical impact:** Frontend-backend contract mismatch undetected by baseline `tsc` because row items were weakly typed or optionally indexed.
- **Proposed fix:** Added `applyRowToForm` + `useEffect` on `activeRowId`, aligned field names to `vw_triage_dispatch_queue`, bound controlled inputs directly, updated matrix ETA cell to `activeRow.harmonized_eta_date`, and rebuilt `src/tonoplast/web_dist/`.
- **Files changed:** `frontend/src/tabs/TriageTab.tsx`, `src/tonoplast/web_dist/*`
- **Regression test added:** Verified via `npx.cmd tsc --noEmit`, `npm.cmd run build`, `tests/test_cockpit_smoke.py::test_spa_dist_and_static_assets_served`, and live browser interactive walkthrough on `http://127.0.0.1:8016` & `http://127.0.0.1:8017`.
- **Retest result:** PASSED (Live Browser & Build)
- **Status:** Closed (Verified in Live Browser)

### BUG-009
- **Title:** Naive comma stripping corrupts EU decimal/thousand/currency numbers (10x–1000x errors); silent numeric coercion
- **Severity:** P0
- **Affected module:** `src/tonoplast/engine/harmonizer.py` (`parse_numeric_value`, `normalize_uom_quantity`), `src/tonoplast/ingestion/loader.py` (`_coerce_numeric_series`, `validate_and_prepare_table`)
- **Reproduction steps:** Parse international strings (`"12,5"`, `"1.250,50"`, `"1.250.000,75"`, `"1 250,50"`, `"$1,250.50"`, `"EUR 1.250,50"`) and ingest `qa/datasets/ingestion_files/semicolon_eu_numbers.csv`.
- **Input dataset:** `qa/golden_results/numeric_parsing_golden.json` (18 cases) & `semicolon_eu_numbers.csv`.
- **Expected result:** `12.5`, `1250.5`, `1250000.75`, `1250.5`, `1250.5`, `1250.5`, plus warnings for non-numeric/empty required values and negative values.
- **Actual result:** Only `8/18` (`44.44%`) parsed accurately (`"12,5"` -> `125.0`, `"1.250,50"` -> `1.2505`, currencies/spaces -> `0.0`), with zero invalid-qty warnings.
- **Root cause:** Blind `.replace(",", "")` stripped decimal commas in European formats and failed on currency prefixes or space/apostrophe grouping.
- **Business impact:** 10x–1000x quantity/price misstatements on European/international supplier sheets.
- **Technical impact:** Data corruption at ingestion and UOM conversion boundaries.
- **Proposed fix:** Add locale-aware `parse_numeric_value()` in `harmonizer.py`, wire into `normalize_uom_quantity()` and `loader.py`, and emit warnings for required empty/non-numeric and negative numeric cells.
- **Files changed:** `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/ingestion/loader.py`
- **Regression test added:** `tests/test_stage2_chaos_and_quality.py::test_s2_international_numeric_and_currency_parsing`, `test_s2_chaos_ingestion_files_semicolon_banner_duplicate_pk_and_corrupt`
- **Retest result:** PASSED (`18/18` golden accuracy, `91/91` pytest)
- **Status:** Closed

### BUG-010
- **Title:** False-positive SKU matches on single shared prefix token, catalog/PO contradiction, and transposed catalog fuzzy lookup
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/harmonizer.py` (`resolve_supplier_sku`, `detect_numeric_transposition`), `src/tonoplast/engine/views.sql` (`vw_asn_harmonized_lineage`, `vw_triage_dispatch_queue`)
- **Reproduction steps:** Evaluate `resolve_supplier_sku()` against `qa/golden_results/sku_matching_golden.json`.
- **Input dataset:** `sku_matching_golden.json` (32 cases) & `ASN-CH-04`, `ASN-CH-09` in `qa/datasets/chaos_workspace/`.
- **Expected result:** `TP=16, FP=0, TN=16, FN=0` (`Precision=1.0, Recall=1.0, F1=1.0`). Different parts sharing category prefix (`ENG-GASKET-ALUM` vs `ENG-CRK-5140-01`), catalog-PO contradictions (`6204ZZ` vs `AXL-HUB-DUC-14`), and multi-digit swaps (`FBD6420ZZ` vs `FBD6204ZZ`) quarantine for human review.
- **Actual result:** `FP=10`, `Precision=0.6154`, `F1=0.7619`.
- **Root cause:** `PO_LINEAGE_FALLBACK` matched any 1 overlapping token (`"ENG"`), `resolve_supplier_sku` and `sku_fast_path` accepted catalog aliases even when contradicting `po_part_num`, `detect_numeric_transposition` only checked 2-char swaps, and catalog fuzzy loop skipped `check_dimension_conflict()`.
- **Business impact:** Wrong shipped components silently cleared against unrelated PO lines.
- **Technical impact:** Unacceptable false-positive rate in automated SKU resolution.
- **Proposed fix:** Tighten `PO_LINEAGE_FALLBACK`, guard catalog/PO mismatch as `CATALOG_PO_MISMATCH_SUSPECTED` (`0.50`), generalize permutation detection in `detect_numeric_transposition()`, and check `check_dimension_conflict()` in catalog fuzzy search.
- **Files changed:** `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/views.sql`
- **Regression test added:** `tests/test_stage2_chaos_and_quality.py::test_s2_sku_matching_golden_precision_recall_f1`, `test_s2_conflicting_catalogs_precedence_and_ap_guards`
- **Retest result:** PASSED (`Precision=1.0, Recall=1.0, F1=1.0`)
- **Status:** Closed

### BUG-011
- **Title:** Conflicting supplier catalogs resolved via `MIN()`, overriding supplier-specific rows with `GLOBAL`, cross-supplier map overwrite, and string bool `"True"` dropped
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/views.sql`, `src/tonoplast/engine/client.py` (`_build_catalog_map`), `src/tonoplast/engine/harmonizer.py` (`load_supplier_catalog_cross_ref`)
- **Reproduction steps:** Load `qa/datasets/chaos_workspace/` (`SUP-CH-02` conflicting `DUAL-SKU-99`; `SUP-CH-01` `SPEC-X1` vs `GLOBAL`), run `compute_analytical_marts()`, and call `load_supplier_catalog_cross_ref()` on `dtype=str` CSV DataFrame.
- **Input dataset:** `qa/datasets/chaos_workspace/supplier_catalog_cross_ref.csv`.
- **Expected result:** `SUP-CH-01` `SPEC-X1` resolves to `PART-SHF-300`; `DUAL-SKU-99` flags `CATALOG_CONFLICT_SUSPECTED` / `SKU_REVIEW_REQUIRED`; `load_supplier_catalog_cross_ref()` reads `"True"` strings and omits conflicting aliases.
- **Actual result:** `MIN()` returned alphabetical `PART-BRG-100` (`GLOBAL` beat supplier-specific, and conflict resolved silently), while `load_supplier_catalog_cross_ref()` returned `{}` on `dtype=str` CSVs.
- **Root cause:** `MIN(xref.internal_part_num)` collapsed distinct/scoped rows identically, global map dicts overwrote conflicting keys, and `df["is_active"] == True` missed string booleans.
- **Business impact:** Silent misrouting of shipments/invoices to wrong SKUs when supplier catalogs conflict or overlap with `GLOBAL` entries.
- **Technical impact:** Loss of supplier precedence and conflict isolation.
- **Proposed fix:** Separate supplier-specific vs `GLOBAL` counts/parts in `views.sql`, quarantine multi-target entries as `CATALOG_CONFLICT_SUSPECTED`, pop conflicting keys in map builders, and normalize string/bool `is_active` in `load_supplier_catalog_cross_ref()`.
- **Files changed:** `src/tonoplast/engine/views.sql`, `src/tonoplast/engine/client.py`, `src/tonoplast/engine/harmonizer.py`
- **Regression test added:** `tests/test_stage2_chaos_and_quality.py::test_s2_conflicting_catalogs_precedence_and_ap_guards`
- **Retest result:** PASSED (`91/91` pytest)
- **Status:** Closed

### BUG-012
- **Title:** 3-Way AP view passes wrong-SKU invoices and misclassifies negative-qty/negative-amount invoices
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/views.sql` (`vw_ap_three_way_reconciliation`)
- **Reproduction steps:** Evaluate `INV-CH-03` (`billed_qty=-5`, `billed_line_amount=-600`) and `INV-CH-05` (`ALIAS-GSK-200` -> `PART-GSK-200` on PO for `PART-BRG-100`).
- **Input dataset:** `qa/datasets/chaos_workspace/supplier_invoices.csv`.
- **Expected result:** `INV-CH-03` flags `INVALID_NEGATIVE_INVOICE` (`approved=0.0`, `disputed=600.0`); `INV-CH-05` flags `SKU_MISMATCH` (`approved=0.0`, `disputed=1500.0`).
- **Actual result:** Both received `SHORT_DELIVERY_VARIANCE`, with `INV-CH-05` approving `$1,500.00` payout.
- **Root cause:** `vw_ap_three_way_reconciliation` lacked negative invoice and `resolved_part_num != po_part_num` checks.
- **Business impact:** Wrong-part supplier invoices could approve cash payout or avoid SKU dispute; negative-qty rows were mislabeled.
- **Technical impact:** Incomplete 3-way AP validation rules.
- **Proposed fix:** Add `has_negative_values` (`INVALID_NEGATIVE_INVOICE`) and `has_sku_mismatch` (`SKU_MISMATCH`) checks to `vw_ap_three_way_reconciliation`, zeroing payable approval on flagged lines.
- **Files changed:** `src/tonoplast/engine/views.sql`
- **Regression test added:** `tests/test_stage2_chaos_and_quality.py::test_s2_conflicting_catalogs_precedence_and_ap_guards`
- **Retest result:** PASSED (`91/91` pytest)
- **Status:** Closed

### BUG-013
- **Title:** Duplicate PKs crash `ingest_table()` atomicity/`500`; Excel banner rows miss auto-mapping; NUL bytes unsanitized
- **Severity:** P1
- **Affected module:** `src/tonoplast/ingestion/loader.py`, `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py`
- **Reproduction steps:** Ingest `duplicate_pk_batch.csv` via `/api/v1/ingest/ASN_LINES_RAW` and load `banner_multisheet.xlsx` & `bad_quotes_nul.csv`.
- **Input dataset:** `qa/datasets/ingestion_files/duplicate_pk_batch.csv`, `banner_multisheet.xlsx`, `bad_quotes_nul.csv`.
- **Expected result:** Duplicate PKs deduplicate cleanly with warning (`200`), banner Excel sheets promote real headers (`2` rows), DuckDB failures roll back atomically and return HTTP `422`.
- **Actual result:** Duplicate PKs raised DuckDB `ConstraintException` (leaving stale CSVs and returning `500`); banner XLSX reported `missing_required` with `0` rows.
- **Root cause:** `validate_and_prepare_table()` lacked PK deduplication, `load_tabular_file()` did not scan past banner rows, and `ingest_table()` mutated memory/disk without DuckDB transaction guards.
- **Business impact:** Common ERP export duplicates or banner title rows break uploads or leave workspace CSVs out of sync with DuckDB.
- **Technical impact:** Unhandled 500s and non-atomic ingest mutations.
- **Proposed fix:** Add `_PRIMARY_KEY_BY_TABLE` deduplication + warning, `_promote_excel_header_if_banner()`, NUL sanitization in `_coerce_string_value`, DuckDB transaction rollback in `ingest_table()`, and `DatabaseWriteError -> 422` in `server.py`.
- **Files changed:** `src/tonoplast/ingestion/loader.py`, `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py`
- **Regression test added:** `tests/test_stage2_chaos_and_quality.py::test_s2_chaos_ingestion_files_semicolon_banner_duplicate_pk_and_corrupt`
- **Retest result:** PASSED (`91/91` pytest)
- **Status:** Closed

### BUG-014
- **Title:** Single-click destructive actions execute without confirmation dialog
- **Severity:** P1
- **Affected module:** `frontend/src/App.tsx`, `frontend/src/components/ConfirmModal.tsx`
- **Reproduction steps:** Click `Workspace -> Clear Workspace Tables` or `Reset Manual Approvals`, or `Load Demo Plant Dataset` over an active uploaded workspace.
- **Expected result:** Accessible confirmation modal gates destructive wipes/overwrites with Cancel default and accurate user row count (excluding internal `POLICY_PARAMETERS`).
- **Actual result:** Immediately wiped tables/approvals in one click (and initial fix counted 6 `POLICY_PARAMETERS` rows so 2 user POs reported `8`).
- **Root cause:** TopCommandBar & CommandPalette wired directly to `api.clearWorkspace()`, `api.resetOverrides()`, and `api.loadDemo()`.
- **Files changed:** `frontend/src/components/ConfirmModal.tsx`, `frontend/src/App.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** Verified live on `http://127.0.0.1:8017` (`2 row(s) loaded` & Cancel preserved workspace)
- **Status:** Closed

### BUG-015
- **Title:** Missing initial loading state, green error banners, silent simulator catch, unguarded Revert, and version flash
- **Severity:** P2
- **Affected module:** `frontend/src/App.tsx`, `StatusBar.tsx`, `TriageTab.tsx`, `SimulatorTab.tsx`
- **Reproduction steps:** Open app cleanly; trigger error on Triage override or Simulator API; inspect `Revert` button on clean row.
- **Expected result:** Loading indicator before initial data arrives; red error alerts (`role="alert"`); `Revert` disabled unless `PLANNER_VERIFIED`; client validation on blank SKU/negative qty.
- **Actual result:** Flashed empty checklist & `v0.3.7` -> `v0.3.5`; rendered override errors inside green success box; Simulator caught errors silently (`catch {}`).
- **Files changed:** `frontend/src/App.tsx`, `frontend/src/components/StatusBar.tsx`, `frontend/src/tabs/TriageTab.tsx`, `frontend/src/tabs/SimulatorTab.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** Verified live on `http://127.0.0.1:8017` + `tsc`/`vite build` exit `0`
- **Status:** Closed

### BUG-016
- **Title:** Missing Stage 2 AP labels, silent True ATP row truncation count, cryptic bucket names, stale profile/option preview
- **Severity:** P2
- **Affected module:** `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, `ImportMapperTab.tsx`
- **Reproduction steps:** View `SKU_MISMATCH`/`INVALID_NEGATIVE_INVOICE` in AP UI, `>200` ATP rows, or change bucket/date mode after picking file in ImportMapper.
- **Expected result:** Human-readable AP badges/hints, honest `Showing X of Y` ATP footer + ATP formula tooltip, auto-repreview on format/mode change, plain-English bucket options, and profile `Clear` reset.
- **Actual result:** Raw uppercase SQL verdicts shown in AP UI, ATP footer omitted `200`-row cap, `ImportMapperTab` required re-uploading file after format change.
- **Files changed:** `frontend/src/tabs/ApReconciliationTab.tsx`, `frontend/src/tabs/InventoryBomTab.tsx`, `frontend/src/tabs/ImportMapperTab.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** `tsc --noEmit` & `npm.cmd run build` exit `0`; ATP footer verified in live browser (`Showing 16 of 16 Storage Bin Record(s)`)
- **Status:** Closed

### BUG-017
- **Title:** Clicking `Approve & Log` with default row selection jumps Detail inspector to adjacent row on re-sort; no grid `Signed` indicator
- **Severity:** P1
- **Affected module:** `frontend/src/tabs/TriageTab.tsx`
- **Reproduction steps:** Open Dispatch Queue with Demo Plant loaded (do not click a row so row 1 `ASN-L-9003` is shown by default) and click `Approve & Log`.
- **Expected result:** Detail inspector stays locked on `ASN-L-9003`, `Revert` stays enabled, and grid marks the line as `Signed`.
- **Actual result:** `selectedAsn` stayed `""`, so re-sorting moved `ASN-L-9003` to row 2 and jumped the inspector onto `ASN-L-9004`.
- **Root cause:** `selectedAsn` state was not committed to `activeRow.asn_line_id` upon override submission.
- **Files changed:** `frontend/src/tabs/TriageTab.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** Verified live on `http://127.0.0.1:8017` (`Detail ASN-L-9003` locked, `Signed` badge visible, `Revert` enabled)
- **Status:** Closed

### BUG-018
- **Title:** Concurrent `/api/v1/simulate` preset clicks fail with HTTP `500` because `compute_simulation_marts()` wrote `SIMULATION_PARAMETERS` outside `_DUCKDB_LOCK`
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/client.py` (`compute_simulation_marts`), `frontend/src/tabs/SimulatorTab.tsx`
- **Reproduction steps:** Open `What-If` tab and click `+3d Transit Delay` immediately while initial baseline simulation is in flight.
- **Expected result:** All concurrent simulation calls serialize cleanly on `_DUCKDB_LOCK` and return `HTTP 200`; UI drops stale out-of-order responses.
- **Actual result:** Raised `HTTP 500 Internal Server Error` during overlapping execution on shared DuckDB connection.
- **Root cause:** `compute_simulation_marts()` called `_sync_simulation_parameters()` outside `_DUCKDB_LOCK` while interleaving baseline/simulated queries.
- **Files changed:** `src/tonoplast/engine/client.py`, `frontend/src/tabs/SimulatorTab.tsx`, `src/tonoplast/web_dist/*`
- **Regression test added:** `tests/test_stage3_ux_and_regressions.py::test_s3_concurrent_simulate_requests_never_raise_500`
- **Retest result:** PASSED (`pytest -v` 92/92 + immediate `+3d Transit Delay` click on `http://127.0.0.1:8017`)
- **Status:** Closed

### BUG-019
- **Title:** `resolve_supplier_sku()` rebuilds catalog n-gram inverted index on every non-exact ASN row inside DuckDB UDF calls
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/client.py`
- **Reproduction steps:** Profile `compute_analytical_marts()` at `20,000` ASN rows with populated `SUPPLIER_CATALOG_CROSS_REF`.
- **Expected result:** N-gram inverted index built once per catalog load/refresh and reused across all ASN rows.
- **Actual result:** `build_ngram_inverted_index()` executed `19,262` times (`10,591.12 ms` cumtime on 20k rows) because `active_catalog is not KNOWN_SUPPLIER_SKU_ALIASES`.
- **Root cause:** `register_duckdb_udfs()` accepted `catalog_map` without an accompanying prebuilt `ngram_index`.
- **Files changed:** `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage5_performance.py::test_s5_no_per_row_ngram_index_rebuild`
- **Retest result:** PASSED (`0` calls inside `compute_analytical_marts()`; `500k` and `1M` benchmarks complete end-to-end)
- **Status:** Closed

### BUG-020
- **Title:** Scalar `pd.to_datetime()` row loop and triple numeric pass in `loader.py` cause 30s+ ingest stalls at 100k+ rows
- **Severity:** P1
- **Affected module:** `src/tonoplast/ingestion/loader.py`
- **Reproduction steps:** Run `validate_and_prepare_table()` on `100,000` `ASN_LINES_RAW` rows with ISO timestamps.
- **Expected result:** Sub-2s validation on `100,000` rows.
- **Actual result:** `import_validate_ms` took `30,794.78 ms` at `100k` rows and timed out at `500k`.
- **Root cause:** `_normalize_timestamp_series()` called `pd.to_datetime()` scalar per row, and `validate_and_prepare_table()` scanned every numeric column three separate times in Python.
- **Files changed:** `src/tonoplast/ingestion/loader.py`
- **Regression test added:** `tests/test_stage5_performance.py::test_s5_10k_validate_and_reconcile_performance_guard`
- **Retest result:** PASSED (`import_validate_ms` dropped from `30,794.78 ms` to `923.06 ms` at `100k` [33.4x] and `9,536.76 ms` at `1M`)
- **Status:** Closed

### BUG-021
- **Title:** Redundant `vw_exposure_summary` full pipeline re-evaluation and unconditional Python UDF calls on clean UOM/ISO dates
- **Severity:** P2
- **Affected module:** `src/tonoplast/engine/client.py`, `src/tonoplast/engine/views.sql`
- **Reproduction steps:** Inspect `compute_analytical_marts()` baseline query stages and `vw_asn_harmonized_lineage` execution plan.
- **Expected result:** Clean identical UOMs and `YYYY-MM-DD` dates evaluate in DuckDB C++ SQL; baseline ROI reuses `risk_df` without re-running `vw_bom_line_starvation_risk`.
- **Actual result:** Baseline executed `vw_exposure_summary` as a second full pipeline pass and crossed Python GIL per row for already-clean `EA`/`YYYY-MM-DD` values.
- **Root cause:** Baseline `compute_analytical_marts()` queried `vw_exposure_summary` separately; `views.sql` lacked C++ SQL fast-paths before `udf_normalize_uom`/`udf_parse_asn_date`.
- **Files changed:** `src/tonoplast/engine/client.py`, `src/tonoplast/engine/views.sql`
- **Regression test added:** `tests/test_stage5_performance.py::test_s5_exposure_summary_matches_sql_view_and_policy_ratio`, `test_s5_views_uom_and_date_fast_path_parity`
- **Retest result:** PASSED (`view_exposure_summary` dropped from `177.63 ms` at 10k / `374.66 ms` at 100k to `< 2.5 ms`; `_fetch_df` calls reduced from `6` to `5`)
- **Status:** Closed

### BUG-022
- **Title:** Uncompiled regexes, eager numeric/dimension scans on low-score pairs, and uncached `_udf_resolve_sku` calls degrade large batch reconciliation
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/client.py`
- **Reproduction steps:** Profile `compute_analytical_marts()` on `20,000` ASN rows after resolving `BUG-019`.
- **Expected result:** Compiled regex patterns, similarity-first pruning, and catalog-versioned UDF memoization keep `_udf_resolve_sku` sub-100ms on 20k batch runs.
- **Actual result:** `detect_numeric_transposition`/`check_dimension_conflict` made `770,480` `re.findall` and `842,394` `_compile` calls totaling `4,739 ms` on 20k rows; 1M reconciliation took `148s`.
- **Root cause:** Per-call uncompiled regex strings inside catalog inner loops and no catalog-invalidated UDF memoization.
- **Files changed:** `src/tonoplast/engine/harmonizer.py`, `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage5_performance.py::test_s5_udf_sku_cache_invalidation_on_catalog_refresh`
- **Retest result:** PASSED (`_udf_resolve_sku` 20k cumtime `5,712.79 ms -> 95.13 ms` [60x]; `1M` full reconciliation `17,076.00 ms` vs `148,097.55 ms`)
- **Status:** Closed

### BUG-023
- **Title:** Non-atomic CSV persistence & missing DuckDB rollback in `ingest_table()` during disk-full (`ENOSPC`) / mid-write errors
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/client.py`
- **Reproduction steps:** Mock `OSError(errno.ENOSPC)` during `to_csv()` inside `ingest_table()` after valid prior ingestion.
- **Expected result:** DuckDB, memory, and original on-disk CSV remain unchanged at prior valid row state with zero orphan temp files.
- **Actual result:** DuckDB committed and memory updated before `to_csv()` failed in-place, creating DB-vs-disk split-brain.
- **Root cause:** `ingest_table()` executed `COMMIT` and updated `self.tables` before direct `df.to_csv()` overwrite.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage6_reliability.py::test_s6_interrupted_import_and_disk_exhaustion_rollback_atomically`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-024
- **Title:** `approve_harmonization_override()` & `_log_audit_event()` write DB/CSV override before audit verification outside a shared transaction
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/client.py`
- **Reproduction steps:** Fail `_log_audit_event()` (audit DB write or disk full) during `approve_harmonization_override()`.
- **Expected result:** DuckDB, memory, and CSVs roll back override atomically when audit persistence fails.
- **Actual result:** Override remained committed in DuckDB + CSV + memory with no corresponding SHA-256 audit row.
- **Root cause:** `INSERT OR REPLACE INTO ASN_PLANNER_OVERRIDES` ran auto-committed prior to CSV update and audit logging.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage6_reliability.py::test_s6_failed_approval_rolls_back_db_csv_and_audit_atomically`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-025
- **Title:** `revert_planner_override()` and `reset_planner_overrides()` wipe memory/CSV and log audit events before DuckDB `DELETE`; `server.py` lacks revert/reset/export error handlers
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py`
- **Reproduction steps:** Inject DB failure on `DELETE FROM ASN_PLANNER_OVERRIDES` during revert or reset; trigger `OSError` on `/api/v1/export/reconciliation`.
- **Expected result:** Failed rollback/reset leaves override intact in DB, memory, CSV, and audit ledger; API endpoints return structured `HTTP 500` JSON `detail`.
- **Actual result:** Memory + CSV were cleared and `"OVERRIDE_REVERTED"` / `"ALL_OVERRIDES_RESET"` appended while DuckDB still held active override.
- **Root cause:** Memory and CSV mutations ran prior to DuckDB `DELETE` without shared transaction wrapper; `server.py` omitted `try/except` wrappers on revert/reset/export.
- **Files changed:** `src/tonoplast/engine/client.py`, `src/tonoplast/api/server.py`
- **Regression test added:** `tests/test_stage6_reliability.py::test_s6_invalid_and_failed_rollback_keeps_db_csv_audit_consistent`, `test_s6_corrupted_upload_and_duplicate_api_requests_and_failed_export`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-026
- **Title:** Corrupted on-disk `.duckdb` file permanently bricks workspace bootstrap even when workspace CSVs are intact
- **Severity:** P1
- **Affected module:** `src/tonoplast/engine/client.py` (`connect`)
- **Reproduction steps:** Write corrupt header bytes to persisted `tonoplast_db.duckdb` or attached `tonoplast.duckdb` with valid CSVs alongside, then call `bootstrap_schema_and_data()`.
- **Expected result:** Engine quarantines corrupt `.duckdb`/`.wal` to `.corrupt.<timestamp>.bak` and cleanly rebuilds DuckDB + marts + SHA-256 chain from persisted CSVs.
- **Actual result:** Raised `DatabaseBootstrapError: IOException: not a valid DuckDB database file`.
- **Root cause:** `connect()` failed fatally on non-lock corruption errors instead of quarantining and recreating the derived `.duckdb` store.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage6_reliability.py::test_s6_corrupted_duckdb_quarantined_and_recovered_from_csvs`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-027
- **Title:** `_log_audit_event()` `event_id` sequence (`len(audit_df) + 1`) collides with surviving row after row-0 ledger deletion tamper (+ non-atomic metadata writes)
- **Severity:** P2
- **Affected module:** `src/tonoplast/engine/client.py`, `src/tonoplast/desktop/workspaces.py`
- **Reproduction steps:** Create 2 approvals (`0001`, `0002`), delete row 0 (`0001`) from `audit_log_ledger.csv`, restart, log new approval on same day.
- **Expected result:** Next event uses sequence `0003` rather than overwriting surviving `0002` row; `workspace.json` writes atomically.
- **Actual result:** Generated duplicate `AUD-...-0002` overwriting row `0002` on DuckDB `INSERT OR REPLACE`.
- **Root cause:** Sequence calculation relied on `len(audit_df) + 1` rather than `max(existing_seqs, len(audit_df)) + 1`.
- **Files changed:** `src/tonoplast/engine/client.py`, `src/tonoplast/desktop/workspaces.py`
- **Regression test added:** `tests/test_stage6_reliability.py::test_s6_ledger_row0_deletion_prevents_event_id_collision_on_next_event`
- **Retest result:** PASSED (`113/113` full pytest run)
- **Status:** Closed

### BUG-028
- **Title:** Exported `.xlsx` reconciliation workbooks permit Excel Formula / CSV Injection (`=`, `+`, `-`, `@`, `\t`, `\r`)
- **Severity:** P0
- **Affected module:** `src/tonoplast/engine/client.py` (`_excel_safe_df`)
- **Reproduction steps:** Ingest supplier CSV containing `=CMD|' /C calc'!A0` or `+HYPERLINK(...)` in `raw_supplier_sku` / `carrier_name`, download `/api/v1/export/reconciliation`.
- **Expected result:** String cells starting with formula metacharacters are prefixed with `'` while numeric columns stay numeric.
- **Actual result:** `_excel_safe_df()` only converted datetimes, exporting unescaped active formula strings like `'=1+1'`.
- **Root cause:** Missing spreadsheet formula prefix neutralization on object/string columns in `_excel_safe_df()`.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage7_security.py::test_s7_excel_export_neutralizes_formula_injection_payloads`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-029
- **Title:** `/api/v1/sql/query` permits arbitrary local file read (`read_text`/`read_csv`/`glob`), secrets disclosure, and multi-statement SQL stacking
- **Severity:** P0
- **Affected module:** `src/tonoplast/api/server.py`, `src/tonoplast/engine/client.py`
- **Reproduction steps:** `POST /api/v1/sql/query` with `SELECT * FROM read_text('...')` or `SELECT 1; SELECT 2`.
- **Expected result:** File/external table functions, secret/env functions, and multi-statement queries rejected with HTTP `400`; DuckDB disables external access natively (`SET enable_external_access = false`).
- **Actual result:** `read_text()` returned `HTTP 200 OK` containing local filesystem file contents.
- **Root cause:** Allowlist only checked leading keyword and missed DuckDB file/env/secret table functions and embedded semicolons; DuckDB left `enable_external_access = true`.
- **Files changed:** `src/tonoplast/api/server.py`, `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage7_security.py::test_s7_sql_query_blocks_injection_multi_statement_and_local_file_read`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-030
- **Title:** `.xlsx`/`.xlsm` uploads lack ZIP decompression bomb and XML `<!ENTITY` safety validation prior to `openpyxl` load
- **Severity:** P1
- **Affected module:** `src/tonoplast/ingestion/loader.py`
- **Reproduction steps:** Pass small deflated `.xlsx` containing 160 MB uncompressed XML entry or `<!ENTITY xxe ...>` payload to `load_tabular_file()` / `/api/v1/ingest/*`.
- **Expected result:** Pre-flight ZIP metadata guard rejects extreme uncompressed size/expansion ratios and `<!ENTITY` declarations without decompressing bomb payloads into memory, while keeping `BadZipFile` HTTP `422` for corrupt files.
- **Actual result:** Compressed payload passed straight to `openpyxl` / `pd.read_excel`.
- **Root cause:** Compressed upload limit only checked wire size, not ZIP entry `file_size`, compression ratio, or XML entity declarations.
- **Files changed:** `src/tonoplast/ingestion/loader.py`
- **Regression test added:** `tests/test_stage7_security.py::test_s7_xlsx_zip_bomb_and_xxe_rejected_safely`
- **Retest result:** PASSED (`test_s2_chaos_ingestion_files_semicolon_banner_duplicate_pk_and_corrupt` HTTP `422` preserved)
- **Status:** Closed

### BUG-031
- **Title:** Unvalidated `schema` identifier parameter allows unsafe DuckDB SQL interpolation via `TONOPLAST_SCHEMA`
- **Severity:** P2
- **Affected module:** `src/tonoplast/engine/client.py`
- **Reproduction steps:** Instantiate `TonoplastClient(schema="tonoplast; DROP TABLE users--")`.
- **Expected result:** Reject non-identifier schema names immediately with `ValueError`.
- **Actual result:** Accepted arbitrary string into f-string SQL templates (`{self.sql_schema}.TABLE`).
- **Root cause:** `TonoplastClient.__init__` trimmed `schema` without identifier regex validation.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage7_security.py::test_s7_schema_identifier_injection_blocked`
- **Retest result:** PASSED (`119/119` full pytest run)
- **Status:** Closed

### BUG-032
- **Title:** CSV/TSV fallback reader silently corrupts UTF-16 LE/BE (BOM and BOM-less) Excel/SAP Unicode exports via `latin-1`
- **Severity:** P1
- **Affected module:** `src/tonoplast/ingestion/loader.py` (`_read_csv_with_fallback`)
- **Reproduction steps:** Pass tab-delimited `utf-16` (`\xff\xfe`) or `utf-16-be` CSV bytes/file to `load_tabular_file()`.
- **Expected result:** Clean column names and row values preserving `00451` and accented characters (`Müller`).
- **Actual result:** `utf-8-sig` / `utf-8` raised `UnicodeDecodeError`, falling through to `latin-1` which produced NUL-padded column headers (`ÿþp\x00o\x00...` / `\x00p\x00o...`).
- **Root cause:** Fallback list omitted BOM and NUL-pattern detection for UTF-16/UTF-32 prior to permissive `latin-1`.
- **Files changed:** `src/tonoplast/ingestion/loader.py`
- **Regression test added:** `tests/test_stage8_compatibility.py::test_s8_csv_encodings_utf8_bom_utf16_le_be_and_latin1`
- **Retest result:** PASSED
- **Status:** Closed

### BUG-033
- **Title:** High-core-count default DuckDB thread pools hit `OutOfMemoryException` under `128 MB` low-memory caps without env configuration
- **Severity:** P2
- **Affected module:** `src/tonoplast/engine/client.py` (`_open_duckdb_connection`)
- **Reproduction steps:** Limit DuckDB to `128MB` on a 16-thread host without adjusting `threads`.
- **Expected result:** Configurable `TONOPLAST_DUCKDB_THREADS` and `TONOPLAST_DUCKDB_MEMORY_LIMIT` env vars allow reliable execution in constrained `128 MB` containers/VMs.
- **Actual result:** `OutOfMemoryException: failed to allocate data of size 32.0 KiB (122.2 MiB/122.0 MiB used)` due to 16 parallel worker buffers.
- **Root cause:** Client did not expose safe env-driven DuckDB `threads` and `memory_limit` settings at connection setup.
- **Files changed:** `src/tonoplast/engine/client.py`
- **Regression test added:** `tests/test_stage8_compatibility.py::test_s8_low_memory_duckdb_limit_and_bundled_package_resources`
- **Retest result:** PASSED (`124/124` full pytest run)
- **Status:** Closed

### BUG-034
- **Title:** Missing global `:focus-visible` indicator and `focus:outline-none` focus suppression across SPA inputs and CommandPalette
- **Severity:** P1
- **Affected module:** `frontend/src/index.css`, `CommandPalette.tsx`, `TriageTab.tsx`, `ApReconciliationTab.tsx`, `ExplorerPane.tsx`, `TopCommandBar.tsx`, `AuditSqlTab.tsx`
- **Reproduction steps:** Press `Tab` sequentially across header buttons, search bars, Command Palette input, and Triage override inputs.
- **Expected result:** High-contrast `2px` focus ring visible on all keyboard-focused interactive controls (WCAG 2.4.7 / 2.4.13).
- **Actual result:** Inputs suppressed outlines (`focus:outline-none`) with faint 1px border changes; buttons relied on browser defaults.
- **Root cause:** `focus:outline-none` utility classes without `:focus-visible` fallback ring in `index.css`.
- **Files changed:** `frontend/src/index.css`, `CommandPalette.tsx`, `TriageTab.tsx`, `ApReconciliationTab.tsx`, `ExplorerPane.tsx`, `TopCommandBar.tsx`, `AuditSqlTab.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** PASSED live on `http://127.0.0.1:8020` (`:focus-visible` verified across header & `Resolved Part Num` input)
- **Status:** Closed

### BUG-035
- **Title:** Clickable Queue/AP table rows, BOM group rows, and Explorer view items inoperable by keyboard and missing `scope="col"` / `aria-selected`
- **Severity:** P1
- **Affected module:** `frontend/src/tabs/TriageTab.tsx`, `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, `AuditSqlTab.tsx`, `components/ExplorerPane.tsx`
- **Reproduction steps:** Navigate tables or DuckDB Explorer using only `Tab`, `Enter`, and `Space`.
- **Expected result:** Interactive rows & Explorer view items accept `Tab`, activate on `Enter`/`Space`, expose `aria-selected`/`aria-expanded`, and tables use `th[scope="col"]`.
- **Actual result:** `<tr>` and `<div>` click handlers were skipped by keyboard `Tab`; table headers lacked `scope="col"`.
- **Root cause:** Non-semantic `onClick` handlers without `tabIndex`, keyboard handlers, or table header `scope`.
- **Files changed:** `TriageTab.tsx`, `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, `AuditSqlTab.tsx`, `ExplorerPane.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** PASSED live on `http://127.0.0.1:8020` (`13/13` Queue rows, `4/4` BOM group `Enter` toggle, `scope="col"` verified)
- **Status:** Closed

### BUG-036
- **Title:** Modal dialog focus trap/restoration gaps, unlabeled icon/search/select controls, missing `role="alert"`, and low muted contrast
- **Severity:** P1
- **Affected module:** `ConfirmModal.tsx`, `CommandPalette.tsx`, `ActivityRail.tsx`, `ExplorerPane.tsx`, `TopCommandBar.tsx`, `StatusBar.tsx`, `App.tsx`, `InventoryBomTab.tsx`, `AuditSqlTab.tsx`
- **Reproduction steps:** Open `CommandPalette` (`Ctrl+K`), `ConfirmModal`, or inspect button/input accessible names across `Queue`, `3-Way AP`, `BOM/ATP`, and `SQL/Audit`.
- **Expected result:** `0` unnamed buttons/links, `0` unlabeled form controls, `role="dialog"` + `aria-modal="true"` + `Tab` trap + focus restore on close, and `role="alert"` on error notices.
- **Actual result:** `CommandPalette` lacked dialog ARIA/restore; `ConfirmModal` lacked `Tab` trap; BOM search filters, SQL preset `<select>`, and drawer icon buttons lacked `aria-label`.
- **Root cause:** Missing ARIA labels/dialog attributes during initial SPA implementation.
- **Files changed:** `ConfirmModal.tsx`, `CommandPalette.tsx`, `ActivityRail.tsx`, `ExplorerPane.tsx`, `TopCommandBar.tsx`, `StatusBar.tsx`, `App.tsx`, `InventoryBomTab.tsx`, `AuditSqlTab.tsx`, `TriageTab.tsx`, `ApReconciliationTab.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** PASSED live on `http://127.0.0.1:8020` (`0` unnamed buttons, `0` unlabeled form controls across all audited tabs)
- **Status:** Closed

### BUG-037
- **Title:** Fixed side-by-side Detail inspector drawer cramps grid columns under 200% zoom or narrow `<1024px` viewports
- **Severity:** P2
- **Affected module:** `frontend/src/tabs/TriageTab.tsx`, `frontend/src/tabs/ApReconciliationTab.tsx`
- **Reproduction steps:** Resize viewport to `768×900` (or apply 200% zoom) on Dispatch Queue or 3-Way AP with Detail inspector open.
- **Expected result:** Master grid and Detail drawer stack vertically cleanly (`flex-col lg:flex-row`).
- **Actual result:** `w-[310px]`/`w-[320px]` drawer stayed side-by-side horizontally, compressing table width.
- **Root cause:** Container used unconditional `flex` row layout without breakpoint stack.
- **Files changed:** `TriageTab.tsx`, `ApReconciliationTab.tsx`, `src/tonoplast/web_dist/*`
- **Retest result:** PASSED live at `768×900` (`final_step_19.png` + `124/124` pytest)
- **Status:** Closed
