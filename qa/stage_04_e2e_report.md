# Stage 4 — End-to-End Business Workflow Testing Report

**Stage:** Stage 4 — End-to-End Business Workflow Testing  
**Status:** `PASS` *(All 10 Scenarios A–J executed end-to-end from CSV upload through REST API, DuckDB analytical views, planner override SHA-256 ledger, 6-sheet Excel `.xlsx` workbook export, and repeat-execution idempotency; `8/8` tests in `tests/test_stage4_e2e_workflows.py` and `100/100` total `pytest` tests + `mkdocs build --strict` pass).*  
**Date:** 2026-12-20  
**Target Version:** `0.3.7` (working tree atop `35e748846a6caa7199f8f1f2e39b1d625b9acc7d`)

---

## 1. Stage Objective

Validate complete operational workflows across realistic multi-table plant scenarios (**Scenarios A through J**) end-to-end rather than isolated unit functions, comparing independent ground-truth calculations against live HTTP API responses, DuckDB analytical views, cryptographic SHA-256 audit records, 6-sheet exported `.xlsx` workbooks, and repeat-execution behavior.

---

## 2. Scope (Scenarios A–J)

Each scenario executed in a clean isolated workspace (`TONOPLAST_DEMO_MODE=false`, `:memory:` DuckDB, FastAPI `TestClient`) through `tests/test_stage4_e2e_workflows.py`:
- **Scenario A:** Normal supplier delivery (`100 EA` @ `500.0`, `50 EA` ATP vs `120 EA` schedule demand, clean 3-way invoice).
- **Scenario B:** Partial supplier delivery (`250/500 EA` shipped, `400 EA` scheduled demand).
- **Scenario C:** Incorrect supplier SKU (`ENG-BRG-6240-01` transposed digits vs PO `ENG-BRG-6204-01` -> quarantine -> manual `POST /api/v1/overrides` -> audit & BOM recovery -> idempotent re-ingest).
- **Scenario D:** Incorrect packaging unit (`10 BOX_100` clearing `1000 EA` false starvation vs `2 MT` -> `EA` with missing `unit_weight_kg=0.0` kept strictly `0.0`).
- **Scenario E:** Invoice quantity exceeds GRN (`90 EA` billed vs `60 EA` received @ `100.0`).
- **Scenario F:** Invoice rate exceeds PO rate (`100 EA` @ `65.0` vs PO `50.0`).
- **Scenario G:** Duplicate invoice submission (`INV-DUP-900` submitted twice for `10,000.0`).
- **Scenario H:** Phantom inventory caused by ERP book inflation, production allocation, and QA hold (`ERP=500`, `WMS=350`, `Alloc=180`, `Hold=120`).
- **Scenario I:** Missing component causing a 2-level BOM shortage (`FG-TOP -> 2*SUB-MID -> 3*RAW-RES` with `10%` scrap allowance on `100` planned units).
- **Scenario J:** Multiple simultaneous procurement exceptions (contradictory catalog + unmatched PO + duplicate ASN + rate overcharge + negative invoice + manual override + read-only SQL check + 6-sheet export + repeat ingest).

---

## 3. Methodology & 9-Point Verification Checklist Per Scenario

For every scenario:
1. Generated CSV payloads programmatically for all applicable workspace tables (`SUPPLIER_MASTER`, `ITEM_MASTER`, `PURCHASE_ORDER_LINES`, `WAREHOUSE_INVENTORY_LEDGER`, `BILL_OF_MATERIALS`, `PRODUCTION_SCHEDULES`, `SUPPLIER_CATALOG_CROSS_REF`, `ASN_LINES_RAW`, `SUPPLIER_INVOICES`).
2. Calculated expected True ATP, BOM gross requirements & deficits, ASN triage verdicts, AP 3-way verdicts/payable/disputed cash, and Executive Summary KPIs independently.
3. Uploaded all files sequentially via `POST /api/v1/ingest/{table}`.
4. Verified `/api/v1/triage`, `/api/v1/inventory`, `/api/v1/starvation`, `/api/v1/ap-discrepancies`, and `/api/v1/summary`.
5. Performed planner overrides via `POST /api/v1/overrides` where applicable.
6. Verified direct DuckDB analytical view state (`POST /api/v1/sql/query`).
7. Verified `GET /api/v1/audit` (`chain_valid == True` and event count).
8. Downloaded `GET /api/v1/export/reconciliation` and parsed all 6 `.xlsx` sheets via `openpyxl` (`Executive_Summary`, `ASN_Reconciliation`, `True_ATP_&_Phantom_Stock`, `BOM_Starvation_Risks`, `AP_3Way_Reconciliation`, `SHA256_Audit_Ledger`).
9. Re-ingested identical CSV batches and verified idempotent row counts, KPI stability, and preserved audit overrides.

---

## 4. Standards and Techniques Used

- **End-to-End Business Process Scenario Testing (ISTQB)**
- **Independent Oracle Comparison:** Analytical math derived outside DuckDB SQL & Python UDFs.
- **Idempotency & Repeat-Execution Testing**

---

## 5. Scenario Matrix & Observed Results

| Scenario | Workflow Tested | Independent Expected | Actual Observed | Exceptions / Audit / Workbook / Repeat | Status |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **A** | Normal delivery | ATP=`50`, Deficit=`0`, Triage=`0`, AP=`CLEAN_3WAY_MATCH` (`50,000.0`) | Identical (`50.0`, `0.0`, `0`, `50,000.0`) | Chain valid; 6-sheet export clean; repeat ingest `1` AP row, `$0` exposure | **PASS** |
| **B** | Partial delivery (`250/500`) | Shipped=`250`, Deficit=`150`, Triage=`CRITICAL_SHORT_SHIPMENT_EXPOSED`, AP=`SHORT_DELIVERY_VARIANCE` (`short=250`, `payable=50,000`) | Identical | Visible in triage & BOM export (`150.0` deficit) | **PASS** |
| **C** | Incorrect SKU + Override | Pre-override: `SKU_REVIEW_REQUIRED` (`NUMERIC_TRANSPOSITION_SUSPECTED`), Deficit=`100`; Post-override: Deficit=`0`, Audit=`1` | Identical | `SHA256_Audit_Ledger` `.xlsx` sheet has `ASN-C-1` with `chain_verified=True`; repeat ASN ingest preserves override & count=`1` | **PASS** |
| **D** | Incorrect packaging unit | `10 BOX_100` -> `1000 EA` (`FALSE_STARVATION_CLEARED_BY_UDF`); `2 MT` w/ `weight=0` -> `0.0` (`CRITICAL_SHORT_SHIPMENT_EXPOSED`) | Identical | Export `ASN_Reconciliation` shows both rows cleanly | **PASS** |
| **E** | Invoice qty > GRN | `INVOICE_EXCEEDS_GRN`, `disputed=3,000.0`, `payable=6,000.0` | Identical | Totals roll into `Executive_Summary` cleanly | **PASS** |
| **F** | Invoice rate > PO rate | `RATE_ABOVE_PO`, `disputed=1,500.0`, `payable=5,000.0` | Identical | Totals roll into `Executive_Summary` cleanly | **PASS** |
| **G** | Duplicate invoice | Row 1 `CLEAN_3WAY_MATCH` (`10,000`), Row 2 `DUPLICATE_INVOICE` (`disputed=10,000`, `approved=0`); Total AP blocked `14,500`, payable `21,000` | Identical (`14,500.0` / `21,000.0`) | Matches `Executive_Summary` (`Blocked AP Cash Leak` / `Approved Clean AP Payable`) | **PASS** |
| **H** | Phantom ATP & Alloc/Hold | `erp_apparent_atp=320`, `phantom=150` (`15,000`), `true_pickable_atp=50`, BOM deficit=`150` | Identical | Matches `Executive_Summary` (`Phantom Stock Units=150`, `Variance=15,000`) | **PASS** |
| **I** | Multi-level BOM shortage | Level-1 `SUB-MID` deficit=`0`; Level-2 `RAW-RES` `gross=660`, `deficit=660`, `hours=0.0`, `revenue_at_risk=1,000,000` | Identical | Exact Level-2 values in API & `BOM_Starvation_Risks` sheet | **PASS** |
| **J** | Simultaneous exceptions + Override + Repeat | Triage: `SKU_REVIEW_REQUIRED`, `UNMATCHED_PO`, `DUPLICATE_PAYLOAD_SUPPRESSED`; AP: `RATE_ABOVE_PO (5,000)`, `INVALID_NEGATIVE_INVOICE (4,000)`; Post-override BOM `PART-J1` deficit=`0.0`; Repeat ingest count=`4`, chain valid | Identical (`9,000.0` blocked cash, `VERIFIED` chain, `4` ASNs, deficit `0.0`) | Verified direct SQL (`/api/v1/sql/query`), 6-sheet export & repeat ingest idempotency | **PASS** |

---

## 6. Test Cases Executed, Passed, Failed & Blocked

- **Stage 4 Suite (`tests/test_stage4_e2e_workflows.py`):**
  - Command: `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage4_e2e_workflows.py`
  - Result: **8 passed, 0 failed** (`11.29s`, covers all 10 Scenarios A–J)
- **Full Regression Suite:**
  - Command: `.\.venv\Scripts\python.exe -m pytest -v`
  - Result: **100 passed, 0 failed** (`81.38s`, 1 Starlette deprecation warning; 0 pandas warnings)
- **Strict Documentation Build:**
  - Command: `.\.venv\Scripts\python.exe -m mkdocs build --strict`
  - Result: exit `0` (`0.69s`)
- **Failed:** `0`
- **Blocked:** `0`

---

## 7. Bugs / Edge Challenges & Small Polish Implemented

- **ISO Timestamp `dayfirst=True` Warning Noise (`src/tonoplast/ingestion/loader.py`):** Executing ISO timestamps (`"2026-10-12 08:00:00"`) inside workspaces configured with default `date_format="DD/MM/YYYY"` emitted pandas `UserWarning` in `_normalize_timestamp_series()` across 7 scenarios. Fixed minimally by detecting ISO-prefixed strings (`YYYY-MM-DD`) and passing `dayfirst=False` cleanly.
- No functional reconciliation defects remained across Scenarios A–J, confirming that Stage 1–3 fixes cleanly propagate end-to-end through workbook exports and repeat execution.

---

## 8. Remaining Risks

- Large-scale throughput and latency (1,000 to 1,000,000 rows), crash/fault-injection recovery, OWASP security hardening, OS compatibility, and WCAG 2.2 AA accessibility remain queued for Stages 5–9.

---

## 9. Stage Exit Decision

**`PASS`** — Every end-to-end business scenario (`A` through `J`) passed all 9 verification dimensions cleanly, `100/100` automated tests pass, and `mkdocs build --strict` exits `0`.
