# Stage 3 — Usability & User Experience Report

**Stage:** Stage 3 — Usability and User Experience Testing  
**Status:** `CONDITIONAL PASS` *(Nielsen 10 heuristic inspection, full 10-workflow cognitive walkthrough, and live automated browser verification on `http://127.0.0.1:8016` and `http://127.0.0.1:8017` completed; 5 UX/concurrency defects fixed [`BUG-014`–`BUG-018`]; `BUG-008` runtime verified; `92/92` pytest + `tsc`/`vite build`/`mkdocs --strict` pass. Status is `CONDITIONAL PASS` because **human usability testing, think-aloud sessions, and real SUS scoring with target domain operators remain pending** external participants).*  
**Date:** 2026-12-20  
**Target Version:** `0.3.7` (working tree atop `35e748846a6caa7199f8f1f2e39b1d625b9acc7d`)

---

## 1. Stage Objective

Evaluate Tonoplast's Cockpit UI from the perspective of non-technical target users — **Procurement Executives, Inventory Managers, Warehouse Employees, Accounts Payable Clerks, and Supply-Chain Managers** — identify friction, misleading feedback, jargon barriers, missing confirmation dialogs, and concurrency/state glitches, implement targeted UX fixes without altering unintended business logic, and verify via live browser walkthrough and automated tests.

---

## 2. Scope & Target Persona Workflows Covered

Evaluated across source inspection (`frontend/src/` — 17 files) and live interactive browser walkthrough (`http://127.0.0.1:8016` & `http://127.0.0.1:8017` via browser tester subagent):
1. Installing / launching & initial empty onboarding (`Workspace Setup Checklist`).
2. Uploading supplier data (`CSV` / `XLSX` / `PDF`, drag-drop & picker).
3. Mapping columns, choosing date formats, and SAP/gross stock bucket modes.
4. Resolving SKU mismatches in Dispatch Queue & Inspector drawer.
5. Resolving UOM mismatches (`CRATE_50` -> `EA`, `MT` -> `EA`, `MT` -> `KG`).
6. Approving & reverting planner overrides (`Approve & Log`, `Revert`, Audit Ledger).
7. Finding Warehouse True Pickable ATP & phantom stock deltas.
8. Understanding BOM line starvation hours & stoppage exposure.
9. Identifying 3-Way AP overbilling, duplicate invoices, rate variance & SKU mismatch.
10. Exporting CSV & 6-sheet Excel reconciliation workbooks (`Export XLSX`).

---

## 3. Methodology

1. **White-Box UI Source Inspection:** Reviewed all React components (`App.tsx`, `TopCommandBar.tsx`, `ActivityRail.tsx`, `ExplorerPane.tsx`, `CommandPalette.tsx`, `StatusBar.tsx`, `tableMeta.ts`) and all 6 tabs (`TriageTab.tsx`, `ImportMapperTab.tsx`, `InventoryBomTab.tsx`, `ApReconciliationTab.tsx`, `SimulatorTab.tsx`, `AuditSqlTab.tsx`).
2. **Nielsen's 10 Usability Heuristics Assessment** + **10-Workflow Cognitive Walkthrough** from persona perspectives.
3. **Interactive Live Browser Walkthrough #1 (`http://127.0.0.1:8016`):** Executed real UI clicks/inputs/uploads across onboarding, CSV upload, confirmation modals, Triage override approval (`BUG-008`), BOM/True ATP, 3-Way AP, What-If presets, Cancel Clear modal, and Export link (`BROWSER_HOST_FACTS` verified).
4. **Root Cause Fixes & SPA Rebuild:** Fixed `BUG-014`–`BUG-018` across React + `client.py`, added `ConfirmModal.tsx` and regression test `tests/test_stage3_ux_and_regressions.py`, rebuilt `src/tonoplast/web_dist/`.
5. **Interactive Live Browser Walkthrough #2 (`http://127.0.0.1:8017`):** Verified all 4 retest items (`0/5` clean load without version flash, `2 row(s)` modal accuracy, `ASN-L-9003` inspector stability + `Signed` badge + `Revert` enabled, and simultaneous What-If `+3d Transit Delay` zero-500 execution).

---

## 4. Nielsen's 10 Usability Heuristics Evaluation

| # | Heuristic | Evaluation & Findings | Remediation Status |
| :---: | :--- | :--- | :--- |
| 1 | **Visibility of System Status** | Initial app load flashed `0/5` empty checklist & hardcoded `v0.3.7`; `Approve & Log` errors rendered in green (`bg-sage-soft`); `Warehouse True ATP` hid `.slice(0,200)` truncation; approved rows lacked a grid `Signed` indicator; `SimulatorTab` showed blank pane while loading. | **Fixed (`BUG-015`, `BUG-016`, `BUG-017`)** |
| 2 | **Match Between System & Real World** | Stock Bucket options showed technical keys (`gross_physical`, `unrestricted_only`); AP UI lacked friendly labels for `SKU_MISMATCH` / `INVALID_NEGATIVE_INVOICE`; dev terms (`DuckDB`, `SHA-256`, `UDF`, table names) still appear in SQL/Explorer views (mitigated by friendly `tableMeta.ts` labels, tooltips, and plain-English bucket options). | **Improved (`BUG-016`)** *(Domain jargon guide remains recommended for onboarding docs)* |
| 3 | **User Control & Freedom** | `ImportMapperTab` lacked a way to clear a loaded `.json` mapping profile; `ConfirmModal` allows `Esc`/Cancel safely; What-If provides `Reset Baseline`; Triage supports `Revert` (now cleanly disabled when no manual override exists). | **Fixed (`BUG-015`, `BUG-016`)** |
| 4 | **Consistency & Standards** | Triage, AP, and Inventory tabs consistently share left-grid + right-inspector layout, `/` search shortcut, and `j`/`k` row stepping; modal follows `role="dialog"` Escape semantics. Notice when Detail inspector stays open at `1440px`, right-most columns (`Resolved Part`) require horizontal scroll in Triage grid. | Verified *(minor horizontal scroll note logged)* |
| 5 | **Error Prevention** | **Critical UX Gap Found:** `Clear Workspace Tables` and `Reset Manual Approvals` ran destructively on a single click without confirmation; `Load Demo` replaced existing rows silently; `Norm Qty` allowed invalid submissions falling back to `'UNKNOWN'`. | **Fixed (`BUG-014`, `BUG-015`)** |
| 6 | **Recognition Rather Than Recall** | Setup Checklist sequences steps 1–5 cleanly; `ImportMapperTab` highlights `Required` vs `Optional` fields and sample values; `True Pickable ATP` formula added as header tooltip. | Verified |
| 7 | **Flexibility & Efficiency of Use** | Keyboard shortcuts (`j`/`k`, `/`, `Ctrl+K`, `Ctrl+B`), Command Palette, mapping profile JSON export/reload, and CSV/XLSX downloads streamline power users. **Concurrency Gap Found:** fast preset click on What-If caused backend `500`. | **Fixed (`BUG-018`)** |
| 8 | **Aesthetic & Minimalist Design** | High-density ERP-inspired layout keeps totals ribbon compact; What-If waterfall renders clear stage bars. Horizontal crowding at `<1440px` when both DuckDB Explorer (`w-60`) and Detail Inspector (`w-[310px]`) are open simultaneously. | Verified *(Ctrl+B / Close Inspector mitigates)* |
| 9 | **Help Users Recognize, Diagnose, and Recover from Errors** | Error alerts now render with red `danger` contrast (`role="alert"`) and explicit actionable text (`"Enter a Resolved Part Num..."`); Simulator errors display dismissible banner instead of `catch {}`. | **Fixed (`BUG-015`)** |
| 10 | **Help & Documentation** | Keyboard shortcut reference inside `Help` menu & Swagger `/docs` link; missing inline procurement glossary/walkthrough modal for first-time non-technical clerks. | Residual recommendation |

---

## 5. Cognitive Walkthrough & Live Browser Tasks Executed

### Live Browser Walkthrough Evidence (`http://127.0.0.1:8016` & `http://127.0.0.1:8017`)

| Workflow Task | Pre-Fix Live Outcome (Port 8016) | Post-Fix Live Outcome (Port 8017) |
| :--- | :--- | :--- |
| **1. Initial Empty Launch** | `0/5` loaded, footer flashed `v0.3.7` -> `v0.3.5` | Clean load (`Connecting...`/`...` -> `v0.3.5`), `0/5` checklist, 0 JS console errors |
| **2. Upload & Map CSV** | Uploaded `sample_po_stage3.csv` (`2 rows`), committed -> `2 POs` | **PASS** — `Ingested 2 row(s) into PURCHASE_ORDER_LINES.`, sidebar = `2`, footer = `2 POs` |
| **3. Load Demo Guard** | Modal said `8 row(s) loaded` (counted `6` `POLICY_PARAMETERS`) | **PASS** — Modal accurately stated `"2 row(s) loaded"` -> loaded `498 ASNs • 16 POs • 11 Inv` |
| **4. SKU/UOM Override (`BUG-008`, `BUG-017`)** | Matrix ETA/UOM & inputs clean; `Approve & Log` succeeded, **but** inspector jumped to `ASN-L-9004` & grid had no override badge | **PASS** — Inspector stayed locked on `ASN-L-9003`, green `Signed` badge appeared, `Revert` stayed enabled |
| **5. What-If Simulation (`BUG-018`)** | Fast click on `+3d Transit Delay` triggered **HTTP 500** race | **PASS** — Immediate `+3d Transit Delay` click succeeded (`HTTP 200`, `Rs 15.39 Cr`, 0 errors) |
| **6. BOM / True ATP / 3-Way AP** | `BOM (19)` & `True ATP (16 of 16)` & `3-Way AP (11 lines, Flagged 8)` verified | **PASS** |
| **7. Destructive Clear Cancel (`BUG-014`)** | Red `Clear Workspace` danger modal rendered; `Cancel` preserved workspace | **PASS** |
| **8. Export XLSX Link** | `/api/v1/export/reconciliation` download control visible & valid | **PASS** |

---

## 6. Human Participant Usability & SUS Metrics Status

> **Strict Reporting Compliance:** Human usability testing with live external procurement, warehouse, and accounts payable participants was **not conducted** in this engineering audit. Per Stage 3 instructions, synthetic/automated tests do **not** represent human usability or System Usability Scale scores.

| Human Evaluation Metric | Status | Note |
| :--- | :---: | :--- |
| Think-Aloud Participant Testing | **PENDING HUMAN PARTICIPANTS** | Requires observation of non-developer procurement, warehouse & AP clerks |
| Real Task Completion Rate / Time on Task | **PENDING HUMAN PARTICIPANTS** | Automated walkthrough took ~1–2 actions per flow, which is NOT human task time |
| User Errors / Assistance Required / Abandoned Tasks | **PENDING HUMAN PARTICIPANTS** | — |
| **System Usability Scale (SUS) Score** | **PENDING HUMAN PARTICIPANTS** | Must not be fabricated without ≥5 human operator surveys |

---

## 7. Passed, Failed & Blocked Tests

- **Automated Backend / Regression Checks (`92 passed, 0 failed`):**
  - `.\.venv\Scripts\python.exe -m pytest -v tests/test_stage3_ux_and_regressions.py` -> **1 passed, 0 failed** (`7.01s`)
  - `.\.venv\Scripts\python.exe -m pytest -v` -> **92 passed, 0 failed** (`75.50s`, 1 deprecation warning)
- **Frontend TypeScript & Build Check:**
  - `cd frontend; npx.cmd tsc --noEmit; npm.cmd run build` -> exit `0` (`vite v6.4.6`, `1644 modules`, built in `2.78s` into `src/tonoplast/web_dist/`)
- **Strict Docs Build:**
  - `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`1.97s`)
- **Live Browser Interactive Runs:** `http://127.0.0.1:8016` & `http://127.0.0.1:8017` completed (`0` blocked origins).
- **Blocked / Deferred (by Participant Availability):** Human think-aloud & SUS survey administration (`PENDING`).

---

## 8. Bugs Discovered & Fixes Implemented (`BUG-014`–`BUG-018`)

- **`BUG-014` (P1):** Added [ConfirmModal.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/components/ConfirmModal.tsx) and gated `Clear Workspace Tables`, `Reset Manual Approvals`, and overwriting user data via `Load Demo Plant Dataset` in [App.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/App.tsx) (excluding internal `POLICY_PARAMETERS` from user row counts).
- **`BUG-015` (P2):** Added `initialLoading` state in `App.tsx`, `...` pending version indicator in [StatusBar.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/components/StatusBar.tsx), error styling + validation + smart `Revert` enablement in [TriageTab.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/tabs/TriageTab.tsx), and error/loading states in [SimulatorTab.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/tabs/SimulatorTab.tsx).
- **`BUG-016` (P2):** Added `SKU_MISMATCH` and `INVALID_NEGATIVE_INVOICE` labels in [ApReconciliationTab.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/tabs/ApReconciliationTab.tsx), honest `Showing X of Y` count & ATP formula tooltip in [InventoryBomTab.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/tabs/InventoryBomTab.tsx), auto-repreview + plain-English bucket options + profile reset in [ImportMapperTab.tsx](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/frontend/src/tabs/ImportMapperTab.tsx).
- **`BUG-017` (P1):** Locked `selectedAsn` before `Approve & Log` / `Revert` in `TriageTab.tsx` and rendered `Signed` badge in the grid for manually overridden rows.
- **`BUG-018` (P1):** Wrapped `compute_simulation_marts()` end-to-end inside `_DUCKDB_LOCK` (`RLock`) in [client.py](file:///d:/JOB/1.Buid_Skill/Opensource/tonoplast/src/tonoplast/engine/client.py) and added request sequencing in `SimulatorTab.tsx`.
- **Stage 1 `BUG-008` Closed:** Verified runtime fix live in browser (`TriageTab` inputs, matrix ETA, and edits persisted cleanly).

---

## 9. Remaining UX Risks & Recommendations

1. **Horizontal Grid Compression at `1440x900`:** When both Explorer (`w-60`) and Right Detail Inspector (`w-[310px]`) are open in `TriageTab`, right-most columns (`Resolved Part`, `Net Risk`) require horizontal scroll unless user collapses Explorer (`Ctrl+B`).
2. **Domain Jargon Onboarding:** Non-technical buyers/warehouse clerks unfamiliar with `DuckDB`, `ATP`, `GRN`, `ASN`, or `SHA-256` would benefit from an optional "Quick Operational Guide" modal linked from the empty checklist / Help menu.
3. **Human SUS Survey:** Schedule a 5-operator think-aloud pilot before declaring commercial UX readiness.

---

## 10. Stage Exit Decision

**`CONDITIONAL PASS`** — All automated functional/regression suites (`92/92`), production frontend build (`tsc` + `vite build`), strict docs build (`mkdocs --strict`), Nielsen 10 heuristic review, and live interactive browser walkthrough fixes passed (`BUG-008` closed; `BUG-014`–`BUG-018` fixed and verified). Marked `CONDITIONAL PASS` strictly because live human participant think-aloud evaluation and real SUS score collection could not be performed without external human operators.
