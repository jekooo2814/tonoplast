# Tonoplast Release Readiness Assessment

**Product:** Tonoplast Community (`v0.3.7` working tree)  
**Assessment Date:** 2026-12-20  
**Overall Recommendation:** **`PILOT READY`** *(Suitable for supervised real-business trials on Windows desktop / controlled Python environments with documented operational guardrails; **not** `PRODUCTION CANDIDATE` due to unexecuted Linux/macOS/Docker runs, offline CVE audit absence, pending human UX/plant validation, and single-currency / per-schedule BOM constraints.)*

---

## Gate Status Across QA Stages (Stages 0–10)

| Stage | Name | Status | Summary |
| :---: | :--- | :---: | :--- |
| 0 | Repository Discovery & Baseline | `PASS` | Clean baseline established (`74 passed`, `tsc` clean, `mkdocs --strict` clean); 10 baseline risks cataloged. |
| 1 | Functional Testing | `PASS` | 13 Stage 1 functional tests added; `BUG-001`–`BUG-008` fixed and verified end-to-end including live browser UI walkthrough. |
| 2 | Supplier Data Chaos & Quality | `PASS` | All 20 chaos scenarios & deterministic `seed=20261220` datasets tested; 5 bugs fixed (`BUG-009`–`BUG-013`); SKU F1 `0.7619 -> 1.0`, Numeric `44.44% -> 100.0%`, Recon `15/15`. |
| 3 | Usability & UX Evaluation | `CONDITIONAL PASS` | Nielsen 10 heuristics, 10-workflow cognitive walkthrough, and 2 live browser runs passed (`BUG-014`–`BUG-018` fixed); conditional because external human operator SUS / think-aloud remains pending. |
| 4 | End-to-End Business Workflows | `PASS` | All 10 Scenarios A–J verified across CSV ingest, API marts, overrides, SHA-256 chain, 6-sheet `.xlsx` export, and repeat execution (`8/8` Stage 4 tests). |
| 5 | Performance & Scalability | `PASS` | Benchmarked `1k`–`1M` rows (`30.05s` total for 1M import+reconcile, `65.01 MB` `.duckdb`, `3.60 GB` Peak OS RAM); fixed `BUG-019`–`BUG-022` (`33.4x` validation @ 100k, `60x` `_udf_resolve_sku`); `0` errors across API Load/Stress/Spike/Soak. |
| 6 | Reliability & Recovery | `PASS` | Fault-injection suite (`8/8` tests) verified `ENOSPC` atomic rollbacks, DB/CSV/audit transactions, corrupt `.duckdb` quarantine rebuild, `SIGKILL` subprocess restarts, duplicate API idempotency, and tamper monotonicity (`BUG-023`–`BUG-027`). |
| 7 | Security & Privacy | `PASS` | OWASP ASVS/WSTG exploit suite (`6/6` tests), source sink audit, `pip check`, and socket/URL monitoring verified (`BUG-028`–`BUG-031`: `.xlsx` formula escaping, `/api/v1/sql/query` LFI/stacking + `enable_external_access=false`, ZIP/XXE bomb blocking, schema regex guard; `0` non-loopback calls). *(Offline `pip-audit`/`bandit` unavailable.)* |
| 8 | Compatibility & Installation | `CONDITIONAL PASS` | Verified Windows 11/Python `3.12.6`, `.whl`/`.tar.gz` build (`45` entries), isolated venv install/upgrade/uninstall/reinstall, Vite/TypeScript build, `UTF-8`–`UTF-16-BE` encodings, ASCII stdio, missing extras, and `128MB` tuning (`BUG-032`–`BUG-033`). Native Linux, macOS, Firefox/Safari, and live Docker untested locally. |
| 9 | Accessibility (WCAG 2.2 AA) | `PASS` | Contrast math, labels/landmarks, `scope="col"`, modal focus traps/restoration, `:focus-visible`, keyboard `Enter` row activation, and `768×900` reflow verified live (`BUG-034`–`BUG-037`, `0` unnamed buttons, `0` unlabeled controls, `0` console/HTTP errors). *(Standalone `axe-core` CLI & NVDA audio not run offline.)* |
| 10 | Product & Business Validation | `CONDITIONAL PASS` | Comparative manual-vs-Tonoplast methodology, operational friction/gap analysis, and practitioner interview protocol documented; human time-motion, error-reduction, adoption, and willingness-to-pay validation remain **PENDING external participants**. |

---

## Final Release Readiness Assessment

### A. Technical Quality
- **Functional Correctness (Verified):** Deterministic-edge reconciliation invariants hold across UOM synonyms (`DZN`, `GROSS`, `BOX_N`, `MT <-> KG <-> EA` with strict `0.0` guard on missing weight), guarded SKU matching (transposition, revision, and catalog conflicts quarantined safely), multi-format dates, True ATP (`max(0, Physical - Allocated - QA Hold)`), recursive BOM explosions (`depth <= 10`, cycle guard, `HISTORICAL_ARCHIVE` excluded), 3-way AP discrepancies (`po_line_matched`, cumulative split invoices, negative amounts), and SHA-256 ledger verification (`124/124` automated `pytest` tests + Scenarios A–J).
- **Data Correctness (Verified on Synthetic & Chaos Fixtures):** Stage 2 `seed=20261220` chaos benchmarks score `SKU Precision = 1.0`, `Recall = 1.0`, `F1 = 1.0`, `Numeric Parsing = 18/18` across EU/Indian/US punctuation, and `Reconciliation = 15/15` with `0` unsafe automatic resolutions. *Remaining domain limit:* `vw_bom_line_starvation_risk` checks shared component ATP independently per assembly schedule row without cross-line inventory pegging, and workspaces assume a single currency (`WorkspaceConfig`).
- **Reliability (Verified):** Crash/restart CSV round-trips preserve `""`, leading zeros (`00123`), and audit hashes (`BUG-004`). Ingest, approval, revert, and reset execute transactionally across DuckDB + atomic `os.replace()` CSVs (`BUG-023`–`BUG-025`). Corrupt `.duckdb`/`.wal` files quarantine cleanly and rebuild from intact CSVs (`BUG-026`), and `SIGKILL` subprocess restarts preserve audit validity (`BUG-027`). *Constraint:* Concurrent multi-process writes on one local workspace folder are unsupported (`_DUCKDB_LOCK` protects single-process threads).
- **Performance (Verified on Windows 11, 16-Thread Host):** Scales cleanly through `1,000,000` ASN rows (`12.98s` import + `17.08s` reconcile = `30.05s` total, `65.01 MB` `.duckdb`, `3,604.07 MB` Peak OS RAM), achieves `0` errors across Load (`92.3 rps`), Stress (`12` workers w/ `/simulate`), Spike (`32` concurrent), and Soak (`0.00 MB` drift). *Caveat:* 1M-row reconciliation requires `~3.6 GB` Peak RAM if full historical archive marts are materialized unfiltered, and `/api/v1/inventory` & `/api/v1/starvation` are unpaginated.
- **Security (Verified Against Exploit Suite; Offline CVE Scan Pending):** Closed critical `.xlsx` formula injection (`BUG-028`), DuckDB `/api/v1/sql/query` local file read (`read_text`/`glob`/`secrets`) + SQL stacking (`BUG-029`), XLSX ZIP/XXE bombs (`BUG-030`), and schema identifier injection (`BUG-031`), and empirically verified `0` non-loopback outbound calls. *Pre-release requirement:* Run online `pip-audit` & `bandit` in CI, and configure `TONOPLAST_API_KEY` + CORS before any non-loopback or multi-user binding.
- **Compatibility (Verified on Windows Only):** Windows 11 / Python `3.12.6`, isolated wheel/sdist lifecycle (`45` assets), Vite/TSC build, Chromium browser, `UTF-8`/`UTF-16-BE`/`Latin-1` encodings, `EUR`/ASCII stdio, and `128MB` low-memory DuckDB config verified. **Untested locally:** Native Linux, macOS, Safari/Firefox, and live Docker containers.

### B. Product Quality
- **Usability (Heuristic Verified; Human SUS Pending):** Destructive confirmations (`ConfirmModal`), explicit client/server validation alerts, `Approve & Log` selection stability + `Signed` badge, plain-English Stock Bucket labels, and honest `Showing X of Y` ATP caps eliminate major UI traps (`BUG-014`–`BUG-018`).
- **Workflow Completeness (Verified):** Full manual-to-audit loop (`Import -> Auto-Map -> Harmonize -> Triage/Approve -> ATP/BOM -> What-If -> 3-Way AP -> SQL/Audit -> 6-Sheet XLSX Export`) runs end-to-end without third-party dependencies. Key functional omissions for complex enterprises: OCR for scanned image PDFs, unattended ERP API connectors in Community Core, shared-component multi-line BOM allocation, and multi-currency FX conversion.
- **Accessibility (Verified Live WCAG 2.2 AA Core):** High-contrast `:focus-visible`, keyboard `Enter`/`Space` row & BOM group navigation, `scope="col"` table headers, modal `Tab` trap/focus restore, `role="alert"` banners, `0` unnamed buttons/inputs across all audited views, and `768×900` responsive drawer reflow verified live (`BUG-034`–`BUG-037`). Offline NVDA/JAWS screen-reader audio and standalone `@axe-core` CLI were not executed.
- **Error Handling & Learnability:** Structured HTTP `400`/`401`/`403`/`413`/`422`/`500` responses with descriptive banners; first-time non-technical clerks still benefit from guided walkthrough coaching due to SQL/DuckDB/SHA-256 terminology in secondary views.

### C. Business Quality *(Strictly Non-Fabricated Status)*
- **Demonstrated Time Savings, Error Reduction, Adoption, Repeat Usage, Willingness to Pay:** **UNVALIDATED IN REAL BUSINESS OPERATIONS.**
  - Machine benchmark timing (`30.05s` @ 1M rows, `~4.5s` @ 100k rows) and `F1 = 1.0` chaos reconciliation demonstrate strong *technical capacity*, **not** human process adoption or commercial PMF.
  - Real baseline vs. Tonoplast field comparisons (`M0 - T1`), real user repeat-cycle retention, and buyer willingness-to-pay interviews must be executed using the Stage 10 validation protocol (`qa/stage_10_product_validation_report.md`).

### D. Critical Findings (Top 10 Discovered Defects & Architectural Risks, Ranked by Business Impact and Technical Severity)

| Rank | ID / Finding | Origin Severity | Impact & Disposition |
| :---: | :--- | :---: | :--- |
| **1** | `BUG-004`: Persistent CSV restart `"" -> NaN` crash & leading-zero SKU/PO truncation (`client.py`) | **P0** | Silent data corruption & startup failure on saved local workspaces -> **Fixed & Verified** (`test_stage1_functional.py`). |
| **2** | `BUG-029`: `/api/v1/sql/query` arbitrary DuckDB local file read (`read_text`) & SQL stacking (`server.py`, `client.py`) | **P0** | Host filesystem disclosure to any API caller -> **Fixed & Verified** (`test_stage7_security.py` + `enable_external_access=false`). |
| **3** | `BUG-009`: Naive comma stripping causing 10x–1000x EU decimal/currency quantity & price distortion (`harmonizer.py`, `loader.py`) | **P0** | Silent financial & inventory order-of-magnitude errors -> **Fixed & Verified** (`test_stage2_chaos_and_quality.py`). |
| **4** | `BUG-028`: Unescaped `=`, `+`, `-`, `@` formulas in exported 6-sheet `.xlsx` audit pack (`client.py`) | **P0** | Spreadsheet formula execution risk on vendor-supplied text -> **Fixed & Verified** (`test_stage7_security.py`). |
| **5** | `BUG-023`–`BUG-026`: Non-atomic `ingest`/override/revert writes & unrecoverable `.duckdb` corruption (`client.py`) | **P1** | Split-brain DB vs. CSV state on `ENOSPC` / error, or bricked workspace on crash -> **Fixed & Verified** (`test_stage6_reliability.py`). |
| **6** | `BUG-010`–`BUG-012`: False-positive SKU joins, conflicting `MIN()` catalog resolution, wrong-SKU / negative-amount AP passes (`harmonizer.py`, `views.sql`) | **P1** | Misrouted parts and missed/corrupted AP cash blocks -> **Fixed & Verified** (`test_stage2_chaos_and_quality.py`). |
| **7** | `BUG-019`–`BUG-022`: Per-row n-gram rebuild & scalar `pd.to_datetime` causing `>137s` timeouts at 500k rows (`harmonizer.py`, `loader.py`) | **P1** | Engine unusable on medium-to-large plant histories (`100k`–`1M` rows) -> **Fixed & Verified** (`30.05s` @ `1M` rows). |
| **8** | `BUG-008`, `BUG-014`, `BUG-018`: Triage form field mismatch, unconfirmed single-click workspace wipes, and `/simulate` HTTP `500` lock race | **P1** | Planner overrides corrupted values, accidental data loss, live UI crash -> **Fixed & Verified in Live Browser**. |
| **9** | `BUG-030`, `BUG-032`: Unbounded `.xlsx` ZIP/XXE decompression bombs & UTF-16 CSV garbling via `latin-1` (`loader.py`) | **P1** | Memory DoS on malicious uploads & corrupted SAP/Excel UTF-16 vendor files -> **Fixed & Verified** (`Stage 7`, `Stage 8`). |
| **10** | **Remaining Product / Ops Constraints (Open Beyond Code Fixes):** Unexecuted external human SUS & plant ROI trials (`Stage 3`/`Stage 10`), untested Linux/macOS/Docker & offline `pip-audit` (`Stage 7`/`Stage 8`), single-currency workspaces, and per-schedule (non-pegged) shared-component BOM evaluation (`views.sql`). | **Open Gap** | Directly governs `PILOT READY` scope and defines the mandatory exit checklist before any `PRODUCTION CANDIDATE` promotion. |

---

### E. Final Recommendation: **`PILOT READY`**

- **Verdict Rationale:** Tonoplast is **NOT READY** for unassisted broad production (`PRODUCTION CANDIDATE` rejected) until multi-OS CI runtime checks (`Linux`, `macOS`, `Docker`), automated `pip-audit` CVE gating, screen-reader spot checks, and real external human/plant trials are completed. At the same time, with all **37 identified technical, chaos, workflow, performance, reliability, security, encoding, and accessibility defects closed and verified (`124/124` pytest + live browser + wheel lifecycle)**, it clearly surpasses `INTERNAL TESTING READY` and is **`PILOT READY` — ready for supervised real-business trials**.
- **Mandatory Pilot Operating Envelope:**
  1. Run initial customer pilots on **Windows 11 (`x64`) / Python `3.12+`** (single workstation per workspace folder, single primary currency per workspace).
  2. Pair real procurement/AP clerks with engineering supervision for Cycles 1–2 using the Stage 10 shadow-run protocol and Stage 3 usability/SUS instrumentation.
  3. Set `TONOPLAST_API_KEY` and explicit CORS rules whenever the API binds beyond `127.0.0.1`, and review multi-FG shared-component schedules manually until cross-line BOM pegging is added.
  4. Execute GitHub Actions `ci.yml` (`Linux` / `macOS` / `Docker`), online `pip-audit`, and signed desktop installer verification prior to promoting beyond pilot status.
