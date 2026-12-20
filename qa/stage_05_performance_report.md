# Stage 5 Report — Performance & Scalability Testing

**Product:** Tonoplast Community (`v0.3.7`)  
**Benchmark Date:** 2026-12-20  
**Stage Status:** **PASS**  

---

## 1. Stage Objective

Independently measure, profile, stress-test, optimize, and re-verify Tonoplast's throughput, latency, memory footprint, CPU utilization, DuckDB storage footprint, API concurrency stability, and UI scalability from `1,000` to `1,000,000` ASN rows.

## 2. Scope

- **ETL & Harmonization Pipeline (`loader.py`, `harmonizer.py`, `client.py`, `views.sql`):**
  - CSV ingestion & schema validation (`load_tabular_file` + `validate_and_prepare_table`)
  - File-backed DuckDB bootstrap & table insertion (`bootstrap_schema_and_data`)
  - Multi-view analytical reconciliation (`compute_analytical_marts`)
  - Recursive multi-level BOM starvation query (`vw_bom_line_starvation_risk`)
  - 6-sheet `.xlsx` export (`export_reconciliation_workbook`)
- **HTTP API (`server.py`):** Load, Stress, Spike, and Soak patterns under concurrent workers.
- **CPU & Allocation Profiling:** `cProfile` + `pstats` on 20,000-row reconciliation + cold unique-SKU fuzzy throughput.
- **Frontend Asset & Rendering Inspection:** Production SPA bundle size (`src/tonoplast/web_dist/`) and DOM row caps.

## 3. Reproducible Hardware & Test Conditions

- **OS:** `Windows-11-10.0.26300-SP0` (`AMD64 Family 25 Model 68 Stepping 1, AuthenticAMD`, `16` logical CPUs)
- **Runtime:** Python `3.12.6` (`.venv`), `duckdb 2.0.1`, `pandas 3.1.2`, `openpyxl 3.1.5`
- **Harness:** [`qa/benchmark_stage5.py`](benchmark_stage5.py) (`seed = 20261220`, deterministic generated ERP master tables + scaled chaos/historical ASN CSV datasets written to a fresh temporary `.duckdb` database per tier).
- **Tools Available vs Unavailable:** `psutil`, `memory_profiler`, and `locust` are not installed in `.venv`. OS memory (`working_set_mb`, `peak_working_set_mb`, `private_mb`) was collected directly via Win32 `psapi.GetProcessMemoryInfo`; API concurrency tests used Python `concurrent.futures.ThreadPoolExecutor` against FastAPI `TestClient`.

## 4. Methodology & Test Types Executed

1. **Scale Sweep (`1,000`, `10,000`, `100,000`, `500,000`, `1,000,000` rows):** Executed baseline sweep (`task-796`, `task-808`) and post-optimization sweeps (`task-916`, `task-932`), plus built-in `python -m tonoplast.benchmarks.scale_benchmark --million-rows` (`task-936`).
2. **Profiling (`cProfile`):** Profiled `compute_analytical_marts()` at `20,000` ASN rows before and after fixes, plus a dedicated cold uncached `10,000` unique-SKU benchmark.
3. **API Load / Stress / Spike / Soak:**
   - **Load:** `60` mixed `GET` requests across `/summary`, `/triage`, `/starvation`, `/ap-discrepancies` (`4` workers).
   - **Stress:** `100` concurrent requests (`75%` `GET` marts, `25%` `POST /api/v1/simulate`) across `12` workers.
   - **Spike:** Sudden burst of `32` simultaneous `/api/v1/triage` calls across `16` workers.
   - **Soak:** `150` sequential alternating `/triage` and `/starvation` cycles tracking OS Working Set stability.

---

## 5. Scale Benchmark Results (Before vs. After Optimization)

### 5.1 Pre-Optimization Baseline (`task-796` / `task-808`)

| Scale (ASN Rows) | Import Validate (ms) | DuckDB Load (ms) | Total Import (ms) | Reconcile Total (ms) | `vw_asn_harmonized_lineage` (ms) | BOM Query (ms) | XLSX Export (ms / KB) | DB Size (MB) | CPU % (1-proc) | Working Set / Peak OS RAM (MB) | Status |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: | :---: |
| **1,000** | 340.82 | 334.90 | 675.72 | 1,104.89 | 314.82 | 158.62 | 467.34 / 23.3 KB | 0.01 | 181.9% | 201.75 / 260.16 | PASS |
| **10,000** | 3,147.33 | 343.02 | 3,490.35 | 2,361.92 | 1,440.62 | 190.88 | 104.81 / 23.0 KB | 0.01 | 128.6% | 280.06 / 372.50 | PASS |
| **100,000** | 30,794.78 | 726.93 | 31,521.71 | 13,413.71 | 11,520.74 | 404.65 | N/A | 9.51 | 110.3% | 407.15 / 699.71 | PASS *(slow)* |
| **500,000** | >137,000 | — | — | — | — | — | — | — | — | — | **TIMEOUT (>180s total)** |
| **1,000,000** | — | — | — | — | — | — | — | — | — | — | **BLOCKED (by 500k timeout)** |

### 5.2 Post-Optimization Results (`task-916` & `task-932`)

| Scale (ASN Rows) | Import Validate (ms) | Speedup vs Base | DuckDB Load (ms) | Total Import (ms) | Reconcile Total (ms) | Speedup vs Base | `vw_asn_harmonized_lineage` (ms) | BOM Query (ms) | XLSX Export (ms / KB) | DB Size (MB) | CPU % | Working Set / Peak / Private (MB) |
| ---: | ---: | :---: | ---: | ---: | ---: | :---: | ---: | ---: | :---: | ---: | ---: | :---: |
| **1,000** | 35.00 | **9.7x** | 377.64 | 412.64 | 851.27 | 1.3x | 208.76 | 160.68 | 463.38 / 23.3 KB | 0.01 | 166.7% | 201.19 / 267.50 / 676.35 |
| **10,000** | 111.52 | **28.2x** | 392.18 | 503.70 | 1,167.93 | **2.0x** | 384.32 | 219.56 | 118.07 / 22.9 KB | 0.01 | 174.4% | 230.29 / 362.80 / 696.27 |
| **100,000** | 923.06 | **33.4x** | 787.49 | 1,710.55 | 2,802.92 | **4.8x** | 1,410.14 | 322.24 | 628.21 / 23.2 KB *(task-932)* | 9.51 | 209.4% | 502.60 / 711.90 / 1,119.16 |
| **500,000** | 4,854.41 | *was timeout* | 2,068.00 | 6,922.41 | 8,737.71 | *was timeout* | 5,755.86 | 723.55 | N/A | 34.26 | 230.6% | 1,084.87 / 2,030.78 / 1,705.85 |
| **1,000,000** | 9,536.76 | *was timeout* | 3,438.29 | 12,975.06 | 17,076.00 | *was timeout* | 11,840.76 | 1,165.36 | N/A | 65.01 | 241.8% | 1,952.97 / 3,604.07 / 2,724.05 |

- **1,000,000-Row Total End-to-End Time (CSV -> Validated -> File-Backed DuckDB -> All Analytical Views):** `30.05 seconds` (`12.98 s` import + `17.08 s` reconcile), `65.01 MB` `.duckdb` disk file, `3,604.07 MB` Peak OS Working Set.
- **Standalone Built-In Benchmark (`python -m tonoplast.benchmarks.scale_benchmark --million-rows`, `task-936`):**
  - Pure vectorized DuckDB aggregation across `10k`, `100k`, `1M` rows: `2.20 ms` (`4.55M rows/s`), `3.24 ms` (`30.86M rows/s`), `13.87 ms` (`72.10M rows/s`).
  - Full 5-view multi-table SQL+UDF reconciliation vs toy single-loop Python (`500..10k` rows): `1,070.44 ms`–`1,695.66 ms` vs `15.94 ms`–`180.86 ms` (`speedup_factor = 0.0–0.1`), reflecting fixed DuckDB query-plan and UDF setup overhead on tiny batches.

---

## 6. API Load, Stress, Spike & Soak Results

Measured cleanly in an isolated process (`task-932`) and verified post-1M sweep (`task-916`):

| Pattern | Config | Errors | Throughput (RPS) | p50 (ms) | p95 (ms) | p99 (ms) | Memory Delta |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | :---: |
| **Load** (baseline) | 60 mixed `GET`, 4 workers | 0 | 104.3 | 36.83 | 49.84 | 51.36 | — |
| **Load** (post-fix clean) | 60 mixed `GET`, 4 workers | 0 | 92.3 | 42.16 | 82.20 | 101.20 | — |
| **Stress** (post-fix clean) | 100 mixed (25% `POST /simulate`), 12 workers | 0 | 6.3 | 1,863.32 | 2,024.97 | 2,035.57 | — |
| **Spike** (post-fix clean) | 32 concurrent `GET /triage`, 16 workers | 0 | — | 198.80 | 259.92 | 278.49 | — |
| **Soak** (post-fix clean) | 150 sequential `/triage` & `/starvation` | 0 | — | 10.67 | 13.22 | — | `0.00 MB` (`386.49 -> 386.49 MB`) |

*(Note: Under 12-worker Stress mixing write-heavy `POST /simulate`, global `_DUCKDB_LOCK` guarantees zero HTTP 500s (`0/100` errors) while serializing concurrent marts evaluations to ~1.86s p50.)*

---

## 7. Profiling (`cProfile`) & Cold Uncached CPU Analysis

- **20,000-Row Baseline Hotspot (`task-808`):** `harmonizer.py:build_ngram_inverted_index` ran `19,262` times consuming `10,591.12 ms` cumtime (rebuilt on every non-exact ASN row because `active_catalog is not KNOWN_SUPPLIER_SKU_ALIASES`); `detect_numeric_transposition` & `check_dimension_conflict` ran `192,620` times with uncompiled regexes; `client.py:_fetch_df` ran `6` queries (`7,461.12 ms`, including redundant `vw_exposure_summary`).
- **20,000-Row Post-Fix Profile (`task-916`):**
  - `compute_analytical_marts`: `1,620.75 ms` total (`_fetch_df`: `5` calls = `1,610.16 ms`).
  - `_udf_resolve_sku`: `95.13 ms` across `19,262` calls (**60.0x faster** than baseline `5,712.79 ms`).
  - `build_ngram_inverted_index`: **0 calls** inside `compute_analytical_marts` (built once on catalog refresh).
- **Cold 100% Unique-SKU Check (`task-932`):** Resolving `10,000` distinct non-matching fuzzy SKUs against a 40-item catalog with zero cache hits took `5,375.36 ms` (`~0.54 ms/SKU`), bound by Python `jaro_winkler_similarity` character loops over fallback candidates.

---

## 8. UI Responsiveness & Payload Observations

- **Compiled Production Bundle (`src/tonoplast/web_dist/assets/`):** `index-B1M2Wemm.js` (`367,490` bytes / `358.9 KB`), `index-DKvcLscN.css` (`36,021` bytes / `35.2 KB`).
- **DOM / API Pagination Guards:**
  - `/api/v1/triage` & `/api/v1/ap-discrepancies` default `limit=100` (`le=5000`); `TriageTab.tsx` caps DOM rows at `250` (`filtered.slice(0, 250)`); `InventoryBomTab.tsx` caps DOM rows at `200` (`filteredInv.slice(0, 200)`).
  - `/api/v1/inventory` and `/api/v1/starvation` return unpaginated JSON lists, and `ApReconciliationTab.tsx` maps all returned API items without a client `.slice()` cap (mitigated in default usage by server `limit=100`).

---

## 9. Confirmed Performance Defects & Fixes (`BUG-019` – `BUG-022`)

1. **`BUG-019` (P1) — Per-row catalog n-gram inverted index rebuild in `resolve_supplier_sku()`:** Passed prebuilt `self._udf_catalog_index` from `TonoplastClient._refresh_udf_catalog_map()` through `register_duckdb_udfs(..., ngram_index=...)`.
2. **`BUG-020` (P1) — `loader.py` O(N) pandas scalar `pd.to_datetime` trap & triple numeric column scans:** Added `datetime.fromisoformat()` fast-path + bounded cache (cap 4096) in `_normalize_timestamp_series()` & `_normalize_date_series()`, single-pass `_coerce_and_count_numeric_series()` with vectorized numeric dtype fast-path, and `_coerce_string_series()` direct `str` fast-path.
3. **`BUG-021` (P2) — Redundant `vw_exposure_summary` full re-scan & unconditional Python UDF calls on clean UOM/ISO dates:** Added pure DuckDB C++ fast-paths in `views.sql` (`vw_asn_harmonized_lineage`) for matching digitless UOMs and `YYYY-MM-DD` `TRY_CAST` dates; computed baseline `roi_row` in `compute_analytical_marts()` directly from `risk_df` + `POLICY_PARAMETERS.EBITDA_MARGIN_RATIO`.
4. **`BUG-022` (P1) — Uncompiled per-call regexes, eager conflict scans, and missing UDF SKU cache:** Precompiled `_DIGITS_RE`, `_NON_ALNUM_RE`, `_REV_PATTERN_RE`, `_SPLIT_TOKEN_RE` in `harmonizer.py`, skipped regex conflict guards whenever `score <= best_jw`, and added bounded (`8192`-entry) catalog-version-invalidated memoization inside `_udf_resolve_sku`.

---

## 10. Regression Test & Build Verification

- **Stage 5 Performance Regression Suite:** [`tests/test_stage5_performance.py`](../tests/test_stage5_performance.py) (`5 passed, 0 failed`, `6.63s`): verifies zero per-row `build_ngram_inverted_index` calls, catalog-update UDF cache invalidation, `vw_exposure_summary` parity under custom `EBITDA_MARGIN_RATIO`, `< 5s` 10k ingest guard, and UOM/Date SQL fast-path edge parity.
- **Full Pytest Suite (post-all-edits):** `.\.venv\Scripts\python.exe -m pytest -v` -> **`105 passed, 0 failed`** (`82.82s`, 1 httpx deprecation warning).
- **Documentation Strict Check:** `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`0.67s`).

---

## 11. Remaining Performance Risks & Stage Exit Decision

- **1M-Row Memory Ceiling (`3.60 GB` Peak Working Set):** `compute_analytical_marts()` materializes full `vw_asn_harmonized_lineage` into a pandas DataFrame (`marts["asn_lineage_mart"]`) even when `99.99%` of rows are `HISTORICAL_ARCHIVE`. Filtering or paginating `asn_lineage_mart` on demand would cut peak 1M RAM substantially.
- **Unfiltered Excel Export:** When `triage_df` is empty, `export_reconciliation_workbook()` exports `asn_df` via cell-styled `openpyxl`, which remains slow on very large active exception sheets (`>50k` rows).
- **Stage Exit Decision:** **PASS** — 1k–1M scaling completed reproducibly in `30.05s` at 1M rows, 28–33x validation speedups & 60x SKU UDF speedups verified, zero errors under Load/Stress/Spike/Soak, and `105/105` tests pass. Awaiting user approval to begin **Stage 6 — Reliability and Recovery**.
