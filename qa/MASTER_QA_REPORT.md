# Tonoplast Master QA Report

**Repository:** `tonoplast-labs/tonoplast`  
**Target Version:** `0.3.7` (`HEAD` = `35e748846a6caa7199f8f1f2e39b1d625b9acc7d` + Stages 1–10 QA Verification & Fixes)  
**Final Release Recommendation:** **`PILOT READY`** *(See [RELEASE_READINESS.md](RELEASE_READINESS.md) Sections A–E)*
**QA Lead Artifacts:** `qa/BASELINE_REPORT.md`, `qa/TEST_STRATEGY.md`, `qa/FEATURE_INVENTORY.md`, `qa/RISK_REGISTER.md`, `qa/BUG_REGISTER.md`, `qa/TEST_COVERAGE.md`, `qa/RELEASE_READINESS.md`, `qa/CHANGELOG.md`, `qa/stage_01_functional_report.md`, `qa/stage_02_data_quality_report.md`, `qa/stage_03_usability_report.md`, `qa/stage_04_e2e_report.md`, `qa/stage_05_performance_report.md`, `qa/stage_06_reliability_report.md`, `qa/stage_07_security_report.md`, `qa/stage_08_compatibility_report.md`, `qa/stage_09_accessibility_report.md`, `qa/stage_10_product_validation_report.md`

---

## Executive Dashboard

| Stage | Objective | Status | Bugs Logged | Fixed | Remaining Blockers |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **0** | Repository Discovery & Baseline | **PASS** | 0 *(10 risks queued)* | 0 | None for Stage 0 |
| **1** | Functional Testing (ISTQB) | **PASS** | 8 (`BUG-001`–`BUG-008`) | 8 | None (`BUG-008` now verified live in browser during Stage 3) |
| **2** | Supplier Data Chaos & Data Quality | **PASS** | 5 (`BUG-009`–`BUG-013`) | 5 | None for Stage 2 |
| **3** | Usability & UX Testing | **CONDITIONAL PASS** | 5 (`BUG-014`–`BUG-018`) | 5 | Real human think-aloud / SUS operator study pending external participants |
| **4** | End-to-End Business Workflows | **PASS** | 0 *(1 timestamp warning fix in `loader.py`)* | — | None for Stage 4 |
| **5** | Performance & Scalability | **PASS** | 4 (`BUG-019`–`BUG-022`) | 4 | None for Stage 5 (`3.60 GB` Peak RAM at 1M rows documented) |
| **6** | Reliability & Recovery | **PASS** | 5 (`BUG-023`–`BUG-027`) | 5 | None for Stage 6 |
| **7** | Security & Privacy | **PASS** | 4 (`BUG-028`–`BUG-031`) | 4 | None for Stage 7 (`pip-audit`/`bandit` not installed in offline `.venv`) |
| **8** | Compatibility & Installation | **CONDITIONAL PASS** | 2 (`BUG-032`–`BUG-033`) | 2 | Native Linux, macOS, Firefox/Safari, and live Docker container runs untested offline on Windows host |
| **9** | Accessibility (WCAG 2.2 AA) | **PASS** | 4 (`BUG-034`–`BUG-037`) | 4 | Standalone `axe-core` CLI & NVDA audio not run offline |
| **10** | Product & Business Validation | **CONDITIONAL PASS** | 0 *(product/ops gaps documented)* | 0 | Live plant time-motion studies, adoption tracking & buyer interviews pending external participants |

---

## Stage 10 — Product and Business Validation + Final Verdict

- **Objective:** Establish manual-vs-Tonoplast operational comparison methodology, document verified value vs. unverified commercial claims, author procurement/inventory/AP practitioner discovery interview guides, and render Final Release Readiness Assessment (Sections A–E).
- **Outcome:** `CONDITIONAL PASS` (`PMF unvalidated without real customers`) — See [stage_10_product_validation_report.md](stage_10_product_validation_report.md) and [RELEASE_READINESS.md](RELEASE_READINESS.md).
- **Final Release Recommendation:** **`PILOT READY`** *(Suitable for supervised real-business trials on Windows 11 / Python `3.12+` under documented single-currency & shared-BOM caveats; **not** `PRODUCTION CANDIDATE` until multi-OS/Docker CI, `pip-audit`, human SUS, and live plant pilot evidence are gathered.)*
- **Total Accounting (Stages 0–10):** `37` confirmed bugs (`BUG-001`–`BUG-037`) logged, fixed, and regression-verified; `124 passed, 0 failed` (`pytest -v`), `mkdocs build --strict` exit `0`.

---

## Stage 9 — Accessibility Testing (WCAG 2.2 AA)

- **Objective:** Audit and remediate WCAG 2.2 AA compliance across keyboard navigation, `:focus-visible`, ARIA labels/landmarks, contrast ratios, error alerts, modal focus management, `scope="col"` data tables, and zoom/responsive reflow.
- **Outcome:** `PASS` — See [stage_09_accessibility_report.md](stage_09_accessibility_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md).
- **Verified Post-Fix Metrics (`http://127.0.0.1:8020` + rebuild):**
  - `Queue`, `3-Way AP`, `BOM/ATP`, and `SQL/Audit` live DOM audit: `0` unnamed buttons (`0/54`, `0/52`, `0/48`, `0/48`), `0` unlabeled controls (`0/7`, `0/2`, `0/4`, `0/3`), `scope="col"` on table headers, `:focus-visible` verified, `Enter` row/BOM-group activation verified, modal `Tab` trap & restore verified, `768×900` reflow stacked cleanly, `0` console/HTTP errors.
  - `cd frontend; npx.cmd tsc --noEmit; npm.cmd run build`: exit `0` (`vite v6.4.6`, `3.27s`).
  - `.\.venv\Scripts\python.exe -m pytest -v`: `124 passed, 0 failed` (`133.71s`, 1 warning).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.80s`).
- **Defects Resolved (`BUG-034`–`BUG-037`):** High-contrast `:focus-visible` rules & `focus:outline-none` removal, keyboard `tabIndex`/`Enter`/`Space` on table/BOM/Explorer rows + `scope="col"`, modal `Tab` trap & close focus restore + complete ARIA labeling + `role="alert"` banners, and `flex-col lg:flex-row` drawer stacking at narrow/zoomed viewports.

## Stage 8 — Compatibility and Installation Testing

- **Objective:** Verify packaging, wheel/sdist build, isolated install/upgrade/uninstall/reinstall, optional extras, file encodings, locales/ASCII stdio, low-memory operation, and frontend build compatibility while reporting only actually tested platforms.
- **Outcome:** `CONDITIONAL PASS` — See [stage_08_compatibility_report.md](stage_08_compatibility_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md). *(Conditional because native Linux, macOS, Firefox/Safari, and live Docker daemon execution were unavailable inside the offline Windows sandbox.)*
- **Verified Post-Fix Metrics:**
  - Wheel/sdist build & isolated venv lifecycle: `tonoplast-0.3.7-py3-none-any.whl` (`45` entries) -> `audit --demo` exit `0`, upgrade exit `0`, uninstall clean (`None`), reinstall exit `0`.
  - `.\.venv\Scripts\python.exe -m pytest tests/test_stage8_compatibility.py -v`: `5 passed, 0 failed` (`11.28s`).
  - `.\.venv\Scripts\python.exe -m pytest -v`: `124 passed, 0 failed` (`119.32s`, 1 warning).
  - `cd frontend; npx.cmd tsc --noEmit; npm.cmd run build`: exit `0` (`vite v6.4.6`, `3.52s`).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.76s`).
- **Defects Resolved (`BUG-032`–`BUG-033`):**
  - `BUG-032` (P1): `_detect_bom_encodings()` in `loader.py` detects UTF-32/UTF-16 BOMs and BOM-less even/odd NUL-byte alternation (`utf-16-be`/`utf-16-le`) prior to `latin-1`.
  - `BUG-033` (P2): Added `_apply_duckdb_runtime_settings()` in `client.py` supporting `TONOPLAST_DUCKDB_THREADS` & `TONOPLAST_DUCKDB_MEMORY_LIMIT` (`128MB` validated cleanly with `threads=1`).

## Stage 7 — Security and Privacy Testing

- **Objective:** Audit and exploit-test Tonoplast against OWASP ASVS/WSTG controls and verify the local-first privacy claim (zero unexpected external network calls).
- **Outcome:** `PASS` — See [stage_07_security_report.md](stage_07_security_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md).
- **Verified Post-Fix Metrics:**
  - `.\.venv\Scripts\python.exe -m pytest tests/test_stage7_security.py -v`: `6 passed, 0 failed` (`7.65s`).
  - `.\.venv\Scripts\python.exe -m pip check`: `No broken requirements found`.
  - `.\.venv\Scripts\python.exe -m pytest -v`: `119 passed, 0 failed` (`100.02s`, 1 warning).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.75s`).
- **Vulnerabilities Resolved (`BUG-028`–`BUG-031`):**
  - `BUG-028` (P0): Escaped leading `=`, `+`, `-`, `@`, `\t`, `\r` string payloads in `_excel_safe_df()` (`client.py`) to prevent Excel formula injection.
  - `BUG-029` (P0): Blocked DuckDB file/secret/env functions (`read_text`, `read_csv*`, `glob`, `duckdb_secrets`, `getenv`, etc.) and embedded `;` in `/api/v1/sql/query` (`server.py`) plus `SET enable_external_access = false` (`client.py`).
  - `BUG-030` (P1): Added `.xlsx` ZIP decompression bomb and `<!ENTITY` XML guard in `loader.py` while keeping HTTP `422` semantics for corrupt/truncated ZIPs.
  - `BUG-031` (P2): Validated `TonoplastClient.schema` against `_VALID_SCHEMA_RE` (`client.py`).

## Stage 6 — Reliability and Recovery Testing

- **Objective:** Verify atomicity, transaction rollback, `ENOSPC`/disk exhaustion safety, crash/process-kill restart persistence, corrupted `.duckdb`/upload recovery, duplicate HTTP idempotency, and audit tamper integrity via fault injection inside disposable test workspaces.
- **Outcome:** `PASS` — See [stage_06_reliability_report.md](stage_06_reliability_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md).
- **Verified Post-Fix Metrics:**
  - `.\.venv\Scripts\python.exe -m pytest tests/test_stage6_reliability.py -v`: `8 passed, 0 failed` (`13.92s`).
  - `.\.venv\Scripts\python.exe -m pytest -v`: `113 passed, 0 failed` (`91.77s`, 1 warning).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.61s`).
- **Defects Resolved (`BUG-023`–`BUG-027`):**
  - `BUG-023`: Atomic temp-CSV staging + `os.replace()` + DuckDB `ROLLBACK` on disk failure in `ingest_table()`.
  - `BUG-024`: Shared `_apply_override_and_audit()` transaction across `ASN_PLANNER_OVERRIDES`, `AUDIT_LOG_LEDGER`, and CSVs.
  - `BUG-025`: Unified `revert_planner_override()` and `reset_planner_overrides()` onto `_apply_override_and_audit()`, eliminating pre-DELETE CSV/audit mutation + added `server.py` `HTTP 500` handlers on revert/reset/export.
  - `BUG-026`: Quarantined corrupted `.duckdb`/`.wal` files (direct & attached same-stem `tonoplast.duckdb`) to `.corrupt.<ts>.bak` and rebuilt cleanly from persisted CSVs.
  - `BUG-027`: Monotonic `next_seq` in `_log_audit_event()` avoiding `event_id` collision after row-0 deletion tamper, plus atomic `_atomic_write_text()` in `workspaces.py`.

## Stage 5 — Performance and Scalability Testing

- **Objective:** Benchmark 1k–1M rows, Load/Stress/Spike/Soak HTTP patterns, CPU/memory profiling, and UI bundle/rendering limits; eliminate confirmed bottlenecks and re-benchmark.
- **Outcome:** `PASS` — See [stage_05_performance_report.md](stage_05_performance_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md).
- **Verified Post-Optimization Metrics:**
  - `100,000` rows: `import_validate=923.06 ms` (**33.4x** vs `30,794.78 ms`), `total_import=1,710.55 ms`, `reconcile_total=2,802.92 ms`, `export=628.21 ms` (`23.2 KB`), `.duckdb=9.51 MB`, `Peak OS RAM=711.90 MB`.
  - `500,000` rows: `import_validate=4,854.41 ms`, `total_import=6,922.41 ms`, `reconcile_total=8,737.71 ms`, `.duckdb=34.26 MB`, `Peak OS RAM=2,030.78 MB` *(previously timed out >137s)*.
  - `1,000,000` rows: `import_validate=9,536.76 ms`, `total_import=12,975.06 ms`, `reconcile_total=17,076.00 ms` (**30.05s total end-to-end**), `bom_query=1,165.36 ms`, `.duckdb=65.01 MB`, `Peak OS RAM=3,604.07 MB`.
  - `cProfile` (`20k` rows): `_udf_resolve_sku=95.13 ms` (**60x** vs `5,712.79 ms`), `0` per-row index rebuilds (`19,262` calls eliminated).
  - API Clean-Process Checks: Load (`92.3 rps`, `p50=42.16 ms`), Stress (`0` errors, `12` workers w/ `/simulate`), Spike (`32` bursts, `p95=259.92 ms`), Soak (`150` reqs, `0.00 MB` leak).
  - `.\.venv\Scripts\python.exe -m pytest -v`: `105 passed, 0 failed` (`82.82s`, 1 warning).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.67s`).
- **Defects Resolved (`BUG-019`–`BUG-022`):** Passed prebuilt `_udf_catalog_index` by reference (`harmonizer.py`/`client.py`), fast-pathed `loader.py` timestamps/dates/numerics/strings, added DuckDB C++ UOM & `YYYY-MM-DD` fast-paths (`views.sql`) + ROI rollup reuse (`client.py`), and precompiled regexes + bounded UDF memoization.

## Stage 4 — End-to-End Business Workflow Testing

- **Objective:** Validate complete operational workflows (Scenarios A–J) end-to-end across CSV ingest, API endpoints, DuckDB views, SHA-256 ledger, 6-sheet Excel export, and repeat execution.
- **Outcome:** `PASS` — See [stage_04_e2e_report.md](stage_04_e2e_report.md).
- **Verified Metrics:**
  - `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage4_e2e_workflows.py`: `8 passed, 0 failed` (`11.29s`).
  - `.\.venv\Scripts\python.exe -m pytest -v`: `100 passed, 0 failed` (`81.38s`, 1 warning).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.69s`).
  - All 6 exported `.xlsx` worksheets (`Executive_Summary`, `ASN_Reconciliation`, `True_ATP_&_Phantom_Stock`, `BOM_Starvation_Risks`, `AP_3Way_Reconciliation`, `SHA256_Audit_Ledger`) and repeat-ingest idempotency verified across Scenarios A–J.
  - Polished `_normalize_timestamp_series()` (`loader.py`) so ISO timestamps ignore `dayfirst=True` warnings cleanly.

## Stage 3 — Usability & User Experience Testing

- **Objective:** Evaluate non-technical usability across Nielsen's 10 heuristics, 10 user workflows, and live interactive browser walkthroughs.
- **Outcome:** `CONDITIONAL PASS` — See [stage_03_usability_report.md](stage_03_usability_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md). *(Conditional because real human think-aloud/SUS collection requires external target users.)*
- **Verified Post-Fix Metrics:**
  - Live interactive browser verification completed on `http://127.0.0.1:8016` and `http://127.0.0.1:8017` (`0` console errors, `0` failed requests post-fix).
  - `.\.venv\Scripts\python.exe -m pytest -v`: `92 passed, 0 failed` (`75.50s`, 1 deprecation warning).
  - `cd frontend; npx.cmd tsc --noEmit; npm.cmd run build`: exit `0` (`vite v6.4.6`, `2.78s`).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`1.97s`).
- **Defects Resolved (`BUG-014`–`BUG-018` + `BUG-008` verified live):**
  - `BUG-014`: Added `ConfirmModal.tsx` gating `Clear Workspace Tables`, `Reset Manual Approvals`, and overwriting user data via `Load Demo` (counting only user tables).
  - `BUG-015`: Added `initialLoading`, error banner styling (`ok`/`err`), client override validation, guarded `Revert`, Simulator error/loading states, and clean version loading (`...`).
  - `BUG-016`: Added `SKU_MISMATCH`/`INVALID_NEGATIVE_INVOICE` badges in AP tab, honest `Showing X of Y` ATP footer + ATP formula tooltip, auto-repreview & plain bucket options + profile reset in ImportMapper.
  - `BUG-017`: Fixed `Approve & Log` / `Revert` selection jump on default row and added grid `Signed` pill.
  - `BUG-018`: Protected `compute_simulation_marts()` under `_DUCKDB_LOCK` (`client.py`) and sequenced `SimulatorTab.tsx` requests, eliminating HTTP `500` on rapid preset clicks.

## Stage 2 — Supplier Data Chaos & Data Quality

- **Objective:** Evaluate precision/recall/safety on messy supplier data across all 20 chaos scenarios (`seed=20261220`) and independent golden truth.
- **Outcome:** `PASS` — See [stage_02_data_quality_report.md](stage_02_data_quality_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md).
- **Verified Post-Fix Metrics:**
  - SKU Matching (`sku_matching_golden.json`, `32` cases): `Precision = 1.0000`, `Recall = 1.0000`, `F1 = 1.0000`, `FP = 0` *(down from `FP = 10`, `Precision = 0.6154`)*, `FN = 0`.
  - Numeric/Currency Parsing (`numeric_parsing_golden.json`, `18` cases): `18/18` (`100.0%`, up from `8/18` / `44.44%`).
  - Reconciliation (`reconciliation_golden.json`, `15` assertions): `15/15` correct detections, `0` missed discrepancies, `0` false alerts, `0` unsafe automatic resolutions *(down from `4`)*.
  - `.\.venv\Scripts\python.exe -m pytest -v`: `91 passed, 0 failed` (`66.78s`, 1 deprecation warning).
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`0.84s`).
- **Defects Resolved (`BUG-009`–`BUG-013`):**
  - `BUG-009` (P0): `parse_numeric_value()` supports US, EU, Indian, space/apostrophe grouping & currency symbols across `loader.py` + `harmonizer.py`, with warnings for empty/non-numeric/negative cells.
  - `BUG-010`: Tightened `PO_LINEAGE_FALLBACK`, flagged `CATALOG_PO_MISMATCH_SUSPECTED`, added `check_dimension_conflict` & digit permutation detection in catalog fuzzy lookup.
  - `BUG-011`: Supplier-specific over `GLOBAL` precedence, conflicting catalog quarantine (`CATALOG_CONFLICT_SUSPECTED` / `SKU_REVIEW_REQUIRED`), conflict-safe maps, and string-bool `"True"` parsing in `load_supplier_catalog_cross_ref()`.
  - `BUG-012`: `vw_ap_three_way_reconciliation` catches `INVALID_NEGATIVE_INVOICE` and `SKU_MISMATCH` (`approved_payable_amount = 0.0`).
  - `BUG-013`: Duplicate PK deduplication with warnings + Excel banner row header promotion (`loader.py`), NUL sanitization, transactional `ingest_table()` (`client.py`), and HTTP `422` mapping (`server.py`).

## Stage 1 — Functional Testing

- **Objective:** Verify all 10 core modules via ISTQB tests, reproduce defects, apply minimal fixes, and rerun full regression checks.
- **Outcome:** `CONDITIONAL PASS` — See [stage_01_functional_report.md](stage_01_functional_report.md) and [BUG_REGISTER.md](BUG_REGISTER.md).
- **Verified Post-Fix Metrics:**
  - `.venv\Scripts\python.exe -m pytest -v tests/test_stage1_functional.py`: `13 passed, 0 failed` (`5.40s`, up from `6 passed, 7 failed` pre-fix).
  - `.venv\Scripts\python.exe -m pytest -v`: `87 passed, 0 failed` (`65.08s`, 1 deprecation warning).
  - `cd frontend; npx.cmd tsc --noEmit; npm.cmd run build`: exit `0` (rebuilt `src/tonoplast/web_dist/`).
  - `.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`1.33s`).
- **Defects Resolved (`BUG-001`–`BUG-008`):**
  - `BUG-001`: Multi-sheet Excel upload without `sheet_name` now resolves matching sheet via `_pick_default_sheet()` in `server.py`.
  - `BUG-002`: `parse_mapping_profile()` validates `table_name` and `target_table`; `ImportMapperTab.tsx` aligned and state-synced.
  - `BUG-003`: `normalize_uom_quantity()` canonicalizes target UOM synonyms (`DZN -> UNIT` = `12.0`) and returns `0.0` on missing/non-positive `unit_weight_kg`.
  - `BUG-004` (P0): `ensure_data_loaded()` uses `_read_persisted_csv()` (`dtype=str, keep_default_na=False`) preventing `NOT NULL` date crash, leading-zero stripping, and audit reload corruption.
  - `BUG-005`: `approve_harmonization_override()` validates dates/quantities and runs DuckDB write before CSV/memory/audit mutation; API returns `422` on invalid input.
  - `BUG-006`: `vw_bom_line_starvation_risk` excludes `HISTORICAL_ARCHIVE` ASN lines.
  - `BUG-007`: `vw_ap_three_way_reconciliation` enforces line-level `po_line_matched`.
  - `BUG-008`: `TriageTab.tsx` aligned to `vw_triage_dispatch_queue` columns and editable inputs; bundle rebuilt into `src/tonoplast/web_dist/`.

---

## Stage 0 — Repository Discovery and Baseline

- **Objective:** Inspect full repository, formulas, tests, dependencies, and git state without modifying product code.
- **Outcome:** `PASS` — See [BASELINE_REPORT.md](BASELINE_REPORT.md).
- **Verified Baseline Metrics:**
  - `.venv\Scripts\python.exe -m pytest -v`: `74 passed, 0 failed` (`42.74s`).
  - `cd frontend; npx.cmd tsc --noEmit`: exit `0`.
  - `.venv\Scripts\python.exe -m mkdocs build --strict`: exit `0` (`2.97s`).
- **Key Baseline Risks Queued for Stage 2–7 Verification:**
  - `RSK-04` (High): `/api/v1/sql/query` external file-read access (`read_text`/`read_csv`) and `_DUCKDB_LOCK` concurrency.
  - `RSK-08` (Medium/High): Excel formula injection in exported `.xlsx` workbooks (`export_reconciliation_workbook`).
  - `RSK-09`–`RSK-10`: Updater `SHA256SUMS.txt` optionality and frontend row truncation (`2000` / `500` caps).
