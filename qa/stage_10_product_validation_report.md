# Stage 10 Report — Product and Business Validation

**Product:** Tonoplast Community (`v0.3.7`)  
**Audit Date:** 2026-12-20  
**Stage Status:** **CONDITIONAL PASS** *(Validation methodology, operational comparison rubric, technical vs. manual benchmark delta baseline, structured buyer/practitioner interview guide, and commercial adoption gap analysis are complete; **actual human field time-motion studies, live plant error-reduction trials, real customer adoption, and willingness-to-pay validation remain PENDING external business participants**).*

> [!IMPORTANT]
> **Strict Validation & PMF Disclaimer:** Do **not** infer product-market fit (PMF), commercial demand, or guaranteed financial ROI from synthetic QA datasets, Stage 5 compute benchmarks, or internal architectural review. Real PMF and operational ROI require observing genuine procurement, warehouse, and accounts payable teams processing live vendor data across repeated replenishment cycles.

---

## 1. Stage Objective

Determine whether Tonoplast is structured to deliver measurable operational value over manual spreadsheet/ERP workflows, establish an empirical comparative validation methodology (Manual Workflow vs. Tonoplast), design a discovery interview protocol for procurement/inventory/AP practitioners, and document real pain points, missing capabilities, workflow friction, adoption barriers, alternatives, willingness-to-pay hypotheses, and buyer/decision-maker criteria.

---

## 2. Operational Comparison Methodology: Manual Workflow vs. Tonoplast

Because no live plant time-motion trial was available in this engineering environment, Stage 10 defines the **controlled A/B field validation protocol** to execute during supervised pilot deployments across **2–4 weekly reconciliation cycles** (split-half or shadow-run against an active ERP team's current Excel/ERP process):

| Operational KPI | Manual Baseline Measurement (`M0`) | Tonoplast Shadow / Pilot Measurement (`T1`) | Comparison Formula & Evidence Source |
| :--- | :--- | :--- | :--- |
| **Supplier Reconciliation Time** | Wall-clock minutes spent opening vendor CSV/XLSX/PDF files, normalizing headers/dates/units (`VLOOKUP`/`XLOOKUP`/PivotTables), and cross-checking against PO & WMS exports | Wall-clock minutes from `Import` column mapping through `Dispatch Queue` exception review and workbook export | `Time Saved = M0 - T1` (timestamped screen/session logs; excludes Stage 5 machine compute `< 2s` on `≤ 100k` rows which sets a machine ceiling only) |
| **SKU Mismatch Identification Time** | Minutes spent filtering `#N/A` / `VLOOKUP` failures, scanning vendor emails/catalogs for prefix drift or transposed digits (`6240` vs `6204`), and verifying against PO | Seconds/minutes inspecting `SKU_REVIEW_REQUIRED` (`NUMERIC_TRANSPOSITION_SUSPECTED`, `SINGLE_TOKEN_OVERLAP`) in Dispatch Inspector | `M0_sku - T1_sku` + count of false auto-matches caught (`Stage 2` synthetic precision = `1.00`) |
| **Manual Corrections Count** | Count of ad-hoc spreadsheet formula edits, copy-paste UOM multipliers (`BOX_100` -> `100`, `MT` -> `1000`), and manual date rewrites per batch | Count of explicit planner approvals logged to `AUDIT_LOG_LEDGER` (`Approve & Log`), separate from automatic deterministic UOM/date resolutions | `Correction Effort Delta = M0_edits - T1_overrides` |
| **Incorrect Matches Rate** | Count of silent wrong-part joins or wrong-locale decimal misreads (`1,250` EU vs `1250`) verified post-hoc by senior buyer audit | Count of false automatic SKU/UOM/AP matches escaping guardrails into "Clean" status | `(M0_bad_match - T1_bad_match) / M0_bad_match` *(Target `T1` false-auto rate = `0%`)* |
| **Invoice Discrepancies Identified** | Count and gross value of duplicate invoices, rate hikes (`RATE_ABOVE_PO`), and GRN overbills (`INVOICE_EXCEEDS_GRN`) caught before AP payment release | Count and blocked cash value automatically flagged in `3-Way AP` & `Executive_Summary` | Verified blocked-cash recovery vs AP baseline ledger |
| **Audit Report Preparation Time** | Minutes spent formatting management exception summaries, ATP/shortage slides, and email sign-off chains | Click-to-export duration for 6-sheet `tonoplast_reconciliation_pack.xlsx` (`SHA256_Audit_Ledger` included) | `M0_report_prep - T1_export` |
| **Errors Missed (Escape Rate)** | Discrepancies discovered after payment release, production line starvation, or quarterly stock count | Discrepancies present in ground-truth plant records missed by Tonoplast views (`FN`) | Must be audited post-cycle by plant controller; `Stage 2` synthetic recall = `1.00` |
| **User Adoption & Repeat Usage** | Baseline reliance on recurring personal Excel templates per analyst | Active analysts running ≥ 2 consecutive weekly cycles without reverting to side-channel `VLOOKUP` sheets (`Day-7`, `Day-30` workspace activity) | Local workspace session frequency & audit event cadence (never inferred from synthetic data) |

---

## 3. Verified Technical Capabilities vs. Unverified Operational Claims

| Value Claim / Capability | Verified Engineering Evidence (Stages 1–9) | What Remains Unverified in Live Plants |
| :--- | :--- | :--- |
| **Batch Ingestion & Schema Mapping** | Auto-maps aliases for SAP, TallyPrime, Zoho, Odoo, NetSuite, Dynamics 365, Shopify, Amazon FBA (`rules/`), supports CSV (`UTF-8`/`UTF-16`/`Latin-1`), XLSX/XLSM (w/ banner stripping), PDF tables, and saves reusable JSON profiles (`Stage 1`, `Stage 2`, `Stage 8`) | How often real mid-market vendor attachments arrive as scanned image PDFs (no OCR built in), multi-table stacked ERP sheets, or password-protected workbooks |
| **Deterministic SKU/UOM/Date Guardrails** | `32/32` golden SKU precision/recall (`F1 = 1.0`), `18/18` EU/Indian/US numeric parsing, `0` fabricated weight-to-count estimates when `unit_weight_kg` missing (`Stage 1`–`Stage 2`, `Stage 4` Scenario D) | Real supplier catalog noise distribution beyond synthetic `seed=20261220` rules; custom site packaging rules (`CTN_24`, inner/outer packs) needing user YAML edits |
| **True ATP & Multi-Level BOM Risk** | Computes `max(0, physical - allocated - qa_hold)` exposing phantom ERP stock; explodes recursive BOMs (`depth ≤ 10`, cycle guard, scrap %) in `1.17s` even alongside `1M` ASN rows (`Stage 4` Scenarios H–I, `Stage 5`) | **Multi-line contention limitation:** `vw_bom_line_starvation_risk` evaluates each schedule row's net deficit independently rather than allocating shared stock by priority order across multiple competing finished goods |
| **3-Way AP Cash Defense** | Catches duplicate invoices, rate overbilling, cumulative split-invoice GRN overbilling (`cumulative_billed > grn_received`), wrong-SKU invoices, and negative-amount anomalies (`Stage 2`, `Stage 4` E–G) | Tolerance policies vary by commodity (fixed `%` vs quantity tolerances), and multi-currency PO/invoice FX conversions are not modeled inside a single workspace |
| **Tamper-Evident Audit & Speed** | Sequential SHA-256 hash chain (`AUDIT_LOG_LEDGER`), atomic rollbacks, `100k` import+reconcile in `~4.5s`, `1M` in `30.05s`, offline local privacy (`0` outbound connections) (`Stage 5`–`Stage 7`) | Whether finance/ISO auditors accept a local CSV-backed SHA-256 workbook when spreadsheet CSV sources remain writable on a planner's workstation |

---

## 4. Confirmed Operational Gaps, Workflow Friction & Adoption Barriers

Synthesizing findings observed directly across Stages 0–9:

1. **Product / Functional Gaps Found During Audit:**
   - **Shared-Component BOM Contention (`views.sql`):** `vw_bom_line_starvation_risk` computes available stock per schedule line without sequential inventory pegging/reservation across competing assembly lines, which can under-report total plant shortfall when two schedules depend on the same constrained component.
   - **Single-Currency Workspace Constraint (`domain_config.py`):** `WorkspaceConfig` formats one workspace currency (`TONOPLAST_CURRENCY_CODE`/`SYMBOL`); multi-currency procurement (USD/EUR supplier invoices against INR/GBP POs) has no built-in FX rate table.
   - **No OCR / Image-PDF Support (`pdf_ingestion`):** `pdfplumber` handles ruled text PDFs cleanly (`tests/test_pdf_ingestion.py`), but scanned vendor invoices/packing slips require external conversion to text/CSV before ingest.
   - **No Unattended ERP Auto-Sync in Community Core (`plugins.py`):** Community Edition provides `ConnectorPlugin` / `AuthProvider` extension hooks, but out-of-the-box onboarding relies on manual ERP CSV/XLSX exports (creating recurring weekly file-export friction).
   - **Single-Process File Concurrency:** Multiple buyers cannot safely write simultaneously into the same local DuckDB/CSV folder; team-wide sharing requires switching to server deployment with `TONOPLAST_API_KEY` authentication enabled.
2. **Usability & Workflow Friction Observed (Stage 3 & Stage 9):**
   - **Technical Terminology Exposure:** Views like `DuckDB Explorer`, `UDF`, `SHA-256`, and SQL console presets remain intimidating to non-technical warehouse or AP clerks without a plain-language glossary modal.
   - **Wide Table Density (`Stage 3`):** Keeping both Explorer (`w-60`) and Detail Inspector (`w-[310px]`) open simultaneously forces horizontal scrolling on standard `1366×768` / `1440×900` procurement laptops unless collapsed (`Ctrl+B`).
   - **9-Table Data Prep Burden:** Full cross-domain capability (`BOM + ATP + ASN + 3-Way AP`) asks a user to assemble up to 9 relational CSVs, though partial ingestion (`Import Checklist`) allows running individual workflows such as AP-only or ASN-vs-PO first.
3. **Adoption Barriers & Existing Alternatives:**
   - **Incumbent Alternatives:** (a) Excel / Google Sheets (`VLOOKUP`, Power Query, ad-hoc macros — free, familiar, zero IT procurement delay, brittle on dirty SKUs/dates); (b) ERP native MRP/MIRO modules (SAP, NetSuite, Odoo — expensive customization, slow change requests, inflexible quarantine rules); (c) Cloud supply-chain visibility/AP SaaS suites (enterprise price tags, multi-month ERP integration, data residency objections).
   - **Primary Switching Barrier:** Habitual spreadsheet inertia + IT data-security reviews even for desktop `.exe` installers (Windows SmartScreen / unsigned binary warnings vs `pip install` requiring developer tooling).
4. **Willingness to Pay & Decision-Maker Requirements *(Hypotheses Requiring Validation)*:**
   - **Community (MIT) vs Commercial Trigger:** Single-plant analysts on Excel will expect free/OSS desktop value for local CSV reconciliation; paid/team budget typically unlocks only for (i) automated ERP connectors (SAP/NetSuite/Tally API sync), (ii) multi-user RBAC & centralized audit logging, and (iii) SSO/compliance guarantees (`Stage 1`–`Stage 7` controls).
   - **Buyer / Decision-Maker Checklist:** Procurement/Finance Heads typically require proof of (1) clean handling of their worst 3 real vendor exports without IT engineering support, (2) signed desktop installer/verified checksums passing endpoint IT security, and (3) documented accuracy on real blocked-cash / prevented-shortage pilots.

---

## 5. Discovery Interview Guide for Procurement, Inventory & AP Professionals

> Use verbatim with **6–10 target practitioners** (Procurement Managers, Materials/MRP Planners, Warehouse Leads, AP Specialists, Plant Controllers) **before pricing or roadmap commitments**:

### A. Current Workflow & Pain Points
1. *"Walk me through the last time a supplier shipment arrived or an invoice didn't match your PO/WMS — what systems or spreadsheets did you open, and where did things break down?"*
2. *"Which file formats and vendor quirks waste the most hours each week (e.g., pack conversions like `BOX`/`CRATE`/`MT`, supplier part codes vs internal SKUs, mixed `DD/MM` vs `MM/DD` dates, or PDF packing slips)?"*
3. *"How do you currently tell the difference between stock shown in your ERP versus stock that is actually free after allocations and QA holds?"*
4. *"When was the last time a missing sub-component stalled a work order or an overbilled/duplicate vendor invoice slipped past AP? What did it cost in firefighting or cash?"*

### B. Product Evaluation & Workflow Friction (Post-Screen-Share / Hands-On Task)
5. *"Upload one anonymized vendor dispatch/invoice sheet and your open POs — without coaching, where did you hesitate or worry you might overwrite or break something?"*
6. *"Look at the `SKU_REVIEW_REQUIRED` flagging and `Approve & Log` workflow: would you trust this enough to skip manual `VLOOKUP` double-checking, or what proof would make you trust it?"*
7. *"Which terms or panels in the Cockpit felt confusing or unnecessary for your day-to-day job?"*
8. *"If two finished goods need the same short component, or you receive foreign-currency invoices, what breaks if you try using this today?"*

### C. Alternatives, Adoption Barriers & Buying Criteria
9. *"What have you already tried (Power Query macros, ERP custom reports, external SaaS portals), and why are you still exporting CSVs into Excel?"*
10. *"What IT, finance, or compliance approvals are mandatory before you can run a local reconciliation tool on real company PO/invoice spreadsheets?"*
11. *"Does keeping 100% of your supplier/pricing data locally on your PC without cloud uploads matter to your security team or your decision?"*
12. *"Between keeping the core workbench free locally versus paying for automated ERP connectors, multi-user team approvals, and SSO/support — what would justify a budget line item, and who signs that check?"*

---

## 6. Stage 10 Exit Decision

- **Status:** **CONDITIONAL PASS**
- **Rationale:** All analytical validation methodology, manual-vs-Tonoplast comparison criteria, verified capability/gap mapping, friction/barrier documentation, and practitioner interview guides are complete and strictly grounded in observed repo & Stage 0–9 evidence. Status remains **CONDITIONAL PASS** because real human plant time-motion studies, adoption tracking, interview transcripts, and willingness-to-pay data have **not** yet been collected from external users.
