# Tonoplast QA Changelog

## 2026-12-20 — Stage 10 (Product & Business Validation & Final Release Readiness Assessment)
- Published `qa/stage_10_product_validation_report.md` defining the manual-vs-Tonoplast field comparison protocol (`M0 - T1` timing, SKU/AP error reduction, adoption/repeat usage), capability vs. plant-gap audit, adoption barrier/pricing hypotheses, and a 12-question procurement/warehouse/AP interview script, explicitly preserving non-fabricated PMF boundaries.
- Completed Sections **A–E** of the Final Release Readiness Assessment in `qa/RELEASE_READINESS.md` (`PILOT READY` for supervised trials; Top 10 ranked findings across `BUG-001`–`BUG-037` and open operational gaps).
- Synced `qa/BUG_REGISTER.md` summary index (`37/37` closed defects), `qa/MASTER_QA_REPORT.md`, and verified final suite (`pytest -v` + `mkdocs build --strict` clean).

## 2026-12-20 — Stage 9 (Accessibility Testing — WCAG 2.2 AA)
- Executed WCAG 2.2 AA contrast luminance audit, TSX/CSS semantic inspection, and two live Playwright Chromium walkthroughs on `http://127.0.0.1:8019` and `http://127.0.0.1:8020` (`browser` subagent).
- Fixed 4 accessibility defects (`BUG-034`–`BUG-037`) across `index.css`, `App.tsx`, `ConfirmModal.tsx`, `CommandPalette.tsx`, `ActivityRail.tsx`, `ExplorerPane.tsx`, `TopCommandBar.tsx`, `StatusBar.tsx`, `TriageTab.tsx`, `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, and `AuditSqlTab.tsx`, rebuilding `src/tonoplast/web_dist/` (`3.27s`).
- Verified `0` unnamed buttons (`0/54`, `0/52`, `0/48`, `0/48`), `0` unlabeled controls (`0/7`, `0/2`, `0/4`, `0/3`), `scope="col"` on table headers, keyboard `Tab`/`Enter` row selection & BOM group expansion, `:focus-visible`, modal `Tab` trap + focus restore, `768×900` responsive stacking, `124/124` pytest pass (`133.71s`), and `mkdocs build --strict` (`0.80s`).
- Published `qa/stage_09_accessibility_report.md` and updated QA tracking documents.

## 2026-12-20 — Stage 8 (Compatibility & Installation Testing)
- Built real wheel & sdist archives (`tonoplast-0.3.7-py3-none-any.whl` [`45` packaged entries] + `.tar.gz`) and executed an isolated fresh-venv install -> CLI `audit --demo` -> upgrade -> uninstall -> reinstall lifecycle test.
- Added `tests/test_stage8_compatibility.py` (`5 passed`) covering `UTF-8`/`UTF-8-SIG`/`UTF-16` LE/BE (BOM & BOM-less)/`Latin-1` encodings, missing `pdfplumber` and `pywebview` graceful fallbacks, `EUR`/`Europe/Berlin` + strict `PYTHONIOENCODING=ascii` CLI execution, and constrained `128MB` DuckDB runtime limits.
- Fixed 2 compatibility bugs (`BUG-032` UTF-16 LE/BE detection in `loader.py` & `BUG-033` `TONOPLAST_DUCKDB_THREADS`/`TONOPLAST_DUCKDB_MEMORY_LIMIT` low-memory tuning in `client.py`).
- Verified `124 passed, 0 failed` (`pytest -v`, `119.32s`), `tsc -b && vite build` (`3.52s`), and `mkdocs build --strict` (`0.76s`).
- Published `qa/stage_08_compatibility_report.md` (explicitly marking Linux, macOS, Firefox/Safari, and live Docker untested locally) and updated QA tracking documents.

## 2026-12-20 — Stage 7 (Security & Privacy Testing)
- Authored OWASP ASVS/WSTG exploit and privacy verification suite `tests/test_stage7_security.py` (6 suites covering DuckDB LFI/multi-statement SQL injection, schema identifier injection, `.xlsx` formula injection, ZIP/XXE bombs, path traversal, CORS, API-key auth, and runtime non-loopback socket/URL isolation).
- Fixed 4 security vulnerabilities (`BUG-028`–`BUG-031`) across `client.py`, `server.py`, and `loader.py` (spreadsheet formula neutralization in `_excel_safe_df()`, LFI/table-function/semicolon blocking + `SET enable_external_access = false`, `.xlsx` ZIP bomb & `<!ENTITY` XML guard preserving `422` for corrupt ZIPs, and `_VALID_SCHEMA_RE` check).
- Verified `pip check` clean, `119 passed, 0 failed` (`pytest -v`, `100.02s`), and `mkdocs build --strict` (`0.75s`).
- Published `qa/stage_07_security_report.md` and updated `BUG_REGISTER.md`, `TEST_COVERAGE.md`, `RELEASE_READINESS.md`, and `MASTER_QA_REPORT.md`.

## 2026-12-20 — Stage 6 (Reliability & Recovery Testing)
- Authored fault-injection and recovery suite `tests/test_stage6_reliability.py` (8 suites covering interrupted imports, `ENOSPC` disk exhaustion, DB write errors, failed approvals/rollbacks/resets, corrupted `.duckdb` recovery, truncated `.xlsx` uploads, duplicate HTTP idempotency, failed exports, subprocess `kill()` restarts, corrupt workspace JSON, and row-0 ledger tampering).
- Fixed 5 reliability defects (`BUG-023`–`BUG-027`) across `client.py`, `server.py`, and `workspaces.py`: atomic temp-file + `os.replace` CSV & metadata writes, shared `_apply_override_and_audit()` DuckDB transactions across overrides + audit ledger + CSVs, automatic quarantine & CSV rebuild for corrupted `.duckdb` files, monotonic `event_id` sequencing after ledger deletion tamper, and HTTP `500` structured `detail` responses on revert/reset/export errors.
- Verified `113 passed, 0 failed` (`pytest -v`, `91.77s`) and `mkdocs build --strict` (`0.61s`).
- Published `qa/stage_06_reliability_report.md` and updated `BUG_REGISTER.md`, `TEST_COVERAGE.md`, `RELEASE_READINESS.md`, and `MASTER_QA_REPORT.md`.

## 2026-12-20 — Stage 5 (Performance & Scalability Testing)
- Built reproducible Stage 5 benchmark harness `qa/benchmark_stage5.py` measuring `1,000` to `1,000,000` ASN rows, Win32 OS working set / peak RAM, CPU utilization, `.duckdb` disk footprint, API Load/Stress/Spike/Soak latency, and `cProfile` hotspots.
- Fixed 4 performance bottlenecks (`BUG-019`–`BUG-022`) across `harmonizer.py`, `loader.py`, `client.py`, and `views.sql` (eliminated per-row n-gram index rebuilds, vectorized/cached timestamp/date/numeric validation, added SQL UOM/date fast-paths & ROI rollup reuse, precompiled regexes, and catalog-versioned `_udf_resolve_sku` memoization).
- Achieved `33.4x` validation speedup at `100k` rows (`30.79s -> 0.92s`), `60x` `_udf_resolve_sku` speedup on 20k profile, and `30.05s` full end-to-end import + reconciliation at `1,000,000` rows (previously timed out at `500k`).
- Added `tests/test_stage5_performance.py` (`5 passed`) and verified `105 passed, 0 failed` (`pytest -v`, `82.82s`) plus `mkdocs build --strict` (`0.67s`).
- Published `qa/stage_05_performance_report.md` and updated `BUG_REGISTER.md`, `TEST_COVERAGE.md`, `RELEASE_READINESS.md`, and `MASTER_QA_REPORT.md`.

## 2026-12-20 — Stage 4 (End-to-End Business Workflow Testing)
- Authored `tests/test_stage4_e2e_workflows.py` (8 comprehensive workflow suites covering Scenarios A through J across multipart CSV ingest, API endpoints, DuckDB SQL views, overrides, SHA-256 chain verification, 6-sheet Excel `.xlsx` exports, and repeat ingestion idempotency).
- Eliminated `UserWarning` in `loader.py::_normalize_timestamp_series()` when parsing ISO-formatted timestamps under `DD/MM/YYYY` workspaces.
- Verified `100 passed, 0 failed` (`pytest -v`, `81.38s`) and `mkdocs build --strict` (`0.69s`).
- Published `qa/stage_04_e2e_report.md` and updated `TEST_COVERAGE.md`, `RELEASE_READINESS.md`, and `MASTER_QA_REPORT.md`.

## 2026-12-20 — Stage 3 (Usability & UX Testing + Live Browser Retest)
- Performed Nielsen 10 heuristics audit, 10-workflow cognitive walkthrough, and 2 live browser verification sessions (`http://127.0.0.1:8016` and `http://127.0.0.1:8017`).
- Fixed 5 defects (`BUG-014`–`BUG-018`) across `ConfirmModal.tsx`, `App.tsx`, `StatusBar.tsx`, `TriageTab.tsx`, `ApReconciliationTab.tsx`, `InventoryBomTab.tsx`, `SimulatorTab.tsx`, `ImportMapperTab.tsx`, and `client.py`, plus closed `BUG-008` in live browser.
- Rebuilt `src/tonoplast/web_dist/`, added `tests/test_stage3_ux_and_regressions.py` (`92 passed, 0 failed`), and verified `mkdocs build --strict`.
- Published `qa/stage_03_usability_report.md` (with human SUS/think-aloud explicitly flagged `PENDING HUMAN PARTICIPANTS`).

## 2026-12-20 — Stage 2 (Supplier Data Chaos & Data Quality)
- Created deterministic Stage 2 generator (`qa/generate_stage2_chaos.py`, `seed=20261220`), evaluator (`qa/evaluate_stage2.py`), chaos datasets (`qa/datasets/`), and independent golden truth (`qa/golden_results/`) spanning all 20 Stage 2 scenarios.
- Quantified baseline vs post-fix metrics: SKU F1 (`0.7619` -> `1.0000`, `FP: 10 -> 0`), Numeric accuracy (`8/18` -> `18/18`), Reconciliation (`11` -> `15/15` with `0` misses/false alerts/unsafe resolutions).
- Fixed 5 confirmed defects (`BUG-009`–`BUG-013`) across `harmonizer.py`, `loader.py`, `views.sql`, `client.py`, and `server.py`.
- Added 4 permanent Stage 2 regression tests in `tests/test_stage2_chaos_and_quality.py` and verified `91 passed, 0 failed` (`pytest -v`) plus `mkdocs build --strict` (`0`).
- Published `qa/stage_02_data_quality_report.md` and updated `BUG_REGISTER.md`, `TEST_COVERAGE.md`, `RELEASE_READINESS.md`, and `MASTER_QA_REPORT.md`.

## 2026-12-20 — Stage 1 (Functional Testing)
- Authored 13 ISTQB black-box/white-box tests in `tests/test_stage1_functional.py` spanning all 10 Stage 1 functional modules (`6 passed, 7 failed` on initial reproduction run).
- Fixed 8 confirmed defects (`BUG-001` through `BUG-008`):
  - `src/tonoplast/api/server.py`: default sheet resolution in `ingest_file()`, `422` validation mapping in `approve_override()`.
  - `src/tonoplast/ingestion/loader.py`: `target_table` validation support in `parse_mapping_profile()`.
  - `src/tonoplast/engine/harmonizer.py`: canonical target UOM resolution (`DZN -> UNIT`) and `0.0` guard for missing/non-positive weight in `MT`/`KG <-> EA`.
  - `src/tonoplast/engine/client.py`: `_CSV_*_COLS` & `_read_persisted_csv()` (`dtype=str, keep_default_na=False`) for lossless workspace CSV reloads; transactional ordering and input validation in `approve_harmonization_override()`.
  - `src/tonoplast/engine/views.sql`: `HISTORICAL_ARCHIVE` filtering in `vw_bom_line_starvation_risk`; `po_line_matched` line-level guard in `vw_ap_three_way_reconciliation`.
  - `frontend/src/tabs/TriageTab.tsx`, `frontend/src/tabs/ImportMapperTab.tsx`, & `src/tonoplast/web_dist/*`: fixed override form column names, cleared-input snap-back, preview bucket/date state sync, profile `table_name` consistency, and rebuilt production SPA bundle.
- Verified post-fix: `pytest -v` (`87 passed, 0 failed`), `npx.cmd tsc --noEmit` (clean), `npm.cmd run build` (exit `0`), `mkdocs build --strict` (exit `0`).
- Published `qa/stage_01_functional_report.md` and updated `BUG_REGISTER.md`, `TEST_COVERAGE.md`, `RELEASE_READINESS.md`, and `MASTER_QA_REPORT.md`.

## 2026-12-20 — Stage 0 (Baseline Discovery)
- Baseline commit verified at `35e748846a6caa7199f8f1f2e39b1d625b9acc7d` (`v0.3.7`).
- Ran baseline automated checks: `pytest -v` (`74 passed`), `npx.cmd tsc --noEmit` (clean), `mkdocs build --strict` (clean).
- Created initial QA documentation suite (`qa/BASELINE_REPORT.md`, `qa/TEST_STRATEGY.md`, `qa/FEATURE_INVENTORY.md`, `qa/RISK_REGISTER.md`, `qa/BUG_REGISTER.md`, `qa/TEST_COVERAGE.md`, `qa/RELEASE_READINESS.md`, `qa/MASTER_QA_REPORT.md`, `qa/CHANGELOG.md`).
- Zero application source or test files modified.
