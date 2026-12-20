# Stage 0 — Baseline Discovery Report

**Project:** Tonoplast (`tonoplast-labs/tonoplast`)  
**Version (pyproject.toml):** `0.3.7` (`server.py` OpenAPI metadata still reports `0.3.3`)  
**Baseline Commit (`HEAD`):** `35e748846a6caa7199f8f1f2e39b1d625b9acc7d` (`feat: support additional regional supplier date formats (#21)`)  
**Date:** 2026-12-20  
**Stage Status:** `PASS` (No application code modified during Stage 0 discovery)

---

## 1. Stage Objective
Establish an empirical, code-verified baseline of the Tonoplast repository before running functional, chaos/data-quality, UX, E2E, performance, reliability, security, compatibility, accessibility, or product validation stages.

## 2. Scope
- Python engine, ingestion, CLI, API, desktop launcher/updater, benchmark, and synthetic data generator (`src/tonoplast/`).
- React + TypeScript + Tailwind Cockpit SPA (`frontend/src/`) and prebuilt bundle (`src/tonoplast/web_dist/`).
- DuckDB DDL (`schema.sql`), analytical views (`views.sql`), and YAML rule packs (`src/tonoplast/rules/`).
- Packaging (`pyproject.toml`, `Dockerfile`, `docker-compose.yml`, `packaging/`), CI/CD (`.github/workflows/`), docs (`docs/`, `mkdocs.yml`), and automated tests (`tests/`).

## 3. Repository & Git Baseline
- `git status`: working tree clean on `main` (`HEAD` = `35e7488`). Note: `git status` reports local `main` is behind `origin/main` by 1 commit; left untouched to preserve baseline state.
- Gitignored runtime artifacts present from pre-QA manual sample testing: `data/exports/sample_test/` and `data/exports/sample_ws/`.

## 4. Baseline Tooling & Dependencies

### Verified Installed in `.venv` (Python 3.12.6)
| Tool / Library | Version | Status |
| :--- | :--- | :--- |
| `duckdb` | `2.0.1` | Available |
| `fastapi` / `starlette` / `uvicorn` | `0.168.0` / `1.10.0` / `0.56.0` | Available |
| `pandas` / `numpy` / `pyarrow` | `3.1.2` / `2.5.5` / `26.0.1` | Available |
| `openpyxl` / `pdfplumber` | `3.1.5` / `0.11.11` | Available |
| `pydantic` / `PyYAML` | `2.14.4` / `6.0.4` | Available |
| `pytest` / `httpx` | `9.2.0` / `0.29.0` | Available |
| `mkdocs` / `mkdocs-material` | `1.6.1` / `9.8.2` | Available |
| `pyinstaller` / `pywebview` | `6.22.3` / `6.2.1` | Available |
| `typescript` (`frontend/`) | `5.8.3` | Available |

### Missing QA Tools in `.venv` (Needed in Later Stages if Requested)
- `pytest-cov`, `hypothesis`, `ruff`, `mypy`, `bandit`, `pip-audit`, `playwright`, `axe-core`, `locust` are **not** installed in `.venv`.

## 5. Baseline Verification Commands & Results

| Check | Command | Outcome | Notes |
| :--- | :--- | :--- | :--- |
| Automated Python Suite | `.venv\Scripts\python.exe -m pytest -v` | **74 passed, 0 failed** (`42.74s`) | `1` Starlette `httpx` deprecation warning |
| Frontend Type Check | `cd frontend; npx.cmd tsc --noEmit` | **Passed** (exit `0`) | Zero TypeScript errors |
| Docs Strict Build | `.venv\Scripts\python.exe -m mkdocs build --strict` | **Passed** (exit `0`, `2.97s`) | Built to gitignored `site/` |

## 6. Business-Critical Calculations Identified
1. **UOM Normalization (`normalize_uom_quantity` in `harmonizer.py`):** Pack-notation expansion (`BOX_100`, `CS100`, `PKT_12`), count units (`DZN`, `GROSS`, `PAIR`, `TH`), bare-pack fallback (`100.0` when `pack_size_ea <= 1.0`), weight/volume/length conversions (`MT ↔ KG ↔ G`, `LB → KG`, `LTR ↔ ML`, `MTR ↔ MM`), and weight-to-EA (`MT`/`KG` ↔ `EA` via `unit_weight_kg`).
2. **SKU Resolution (`resolve_supplier_sku` in `harmonizer.py`):** Exact PO match (`1.00`), ECO revision mismatch guard (`0.70`), numeric transposition guard (`0.65`), hyphen normalization (`0.98`), vendor prefix stripping (`0.96`), `SUPPLIER_CATALOG_CROSS_REF` alias (`0.95`), PO token similarity (`0.89`), Jaro-Winkler with dimension conflict guard (`>= 0.93` auto / `0.85–0.93` review band), PO lineage fallback (`0.82`), and `UNRESOLVED` (`0.00`).
3. **Date Parsing (`parse_asn_date` in `harmonizer.py`):** Unix epoch seconds (`2000–2050`), Excel serial (`35000–65000`), compact EDI (`YYYYMMDD`), ISO, regional delimited (`DD/MM/YYYY` vs `MM/DD/YYYY` with spaced dot support), named months (`Sept` -> `Sep`), and invalid calendar rejection.
4. **True ATP & Phantom Stock (`vw_inventory_true_atp` in `views.sql`):**
   - `phantom_inventory_qty = GREATEST(0.0, erp_system_on_hand_qty - wms_physical_counted_qty)`
   - `true_pickable_atp_qty = GREATEST(0.0, wms_physical_counted_qty - allocated_to_prod_qty - quality_hold_qty)`
5. **Recursive BOM Starvation & Financial Exposure (`vw_bom_line_starvation_risk` & `vw_exposure_summary` in `views.sql`):**
   - Recursive BOM tree up to depth 10 with cycle prevention (`INSTR(bt.bom_path, ...) = 0`), cumulative `qty_per_assembly * (1 + scrap_allowance_pct)`.
   - `true_net_deficit_qty`, `hours_to_starvation_harmonized`, `starved_parent_units_net`, `revenue_at_risk_net`, `plant_idle_cost`, `expedited_freight_cost`, `contribution_margin_at_risk`, `total_stoppage_exposure`.
6. **What-If Simulation & Attribution Waterfall (`compute_simulation_marts` in `client.py`):** Sequential 4-stage attribution (`Baseline → Transit Drift → Quarantine Defect → Demand Surge`) using session-isolated `SIMULATION_PARAMETERS`.
7. **3-Way AP Reconciliation (`vw_ap_three_way_reconciliation` in `views.sql`):** Duplicate invoice detection (`ROW_NUMBER()`), PO-line explicit GRN + ASN aggregation, cumulative split-invoice GRN capacity tracking (`prior_billed_qty`, `remaining_grn_qty`, `covered_grn_qty`), `qty_overbill_amount`, `rate_overcharge_amount`, `short_delivery_qty`, `disputed_cash_amount`, and `approved_payable_amount`.
8. **SHA-256 Audit Chain (`_log_audit_event`, `get_verified_audit_ledger` in `client.py`):** Sequential hash chaining from `GENESIS_HASH` across pipe-delimited override/rollback/reset records.

## 7. Existing Failures & Untested Functionality
- **Existing Failures:** `0` failing tests in the baseline suite (`74 passed`).
- **Critical Untested Functionality Identified at Baseline:**
  1. Persistent CSV reload (`ensure_data_loaded()`) after process restart when optional ASN string fields are `""` or IDs/dates have leading zeros or `audit_log_ledger.csv` contains numeric-like/blank fields.
  2. Atomicity of `approve_harmonization_override()` when DuckDB `INSERT` fails after `_log_audit_event()` / CSV write.
  3. Frontend `TriageTab` override form binding (`normalized_uom`/`po_ordered_uom`/`normalized_eta_date` vs view columns `canonical_uom`/`harmonized_eta_date`) — no automated browser/React unit tests exist!
  4. Security of `POST /api/v1/sql/query` against DuckDB external file-read functions (`read_text`, `read_csv`, `glob`) and concurrent thread-safety (`_DUCKDB_LOCK` omission).
  5. `normalize_uom_quantity()` target synonym resolution when `target_uom` is an alias in `UOM_SYNONYM_MAP` (e.g. `UNIT`, `SET`) paired with `DZN`/`GROSS`/`PAIR`/`TH`.
  6. Multi-schedule shared-component inventory contention in `vw_bom_line_starvation_risk`, `HISTORICAL_ARCHIVE` filtering in `asn_line_agg`, and `po_line_matched` vs `po_exists` handling in `vw_ap_three_way_reconciliation`.
  7. Scale/stress performance at 100k–1M rows, malformed/corrupted spreadsheet resilience, formula injection in `.xlsx` exports, and WCAG 2.2 AA accessibility.

## 8. Stage 0 Exit Decision
- **Status:** `PASS`
- **Rationale:** Full repository structure, calculations, test coverage, risks, and baseline metrics (`74 passed`, `tsc` clean, `mkdocs --strict` clean) are documented without modifying any source code. Ready to proceed to **Stage 1 — Functional Testing** upon approval.
