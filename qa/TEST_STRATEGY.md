# Tonoplast QA Test Strategy

## 1. Guiding Principles
- **Implementation as Source of Truth:** Validate against actual behavior in Python, DuckDB SQL, FastAPI, and React — never assume docs or demo screenshots reflect production correctness.
- **Deterministic & Reproducible:** Seed all synthetic chaos generators (`seed=202610` and dedicated QA seeds), isolate test workspaces in temporary directories, and never touch real user workspaces.
- **Incremental Gate Discipline:** Execute Stages 0–10 sequentially; record actual results, fix confirmed defects with minimal safe patches and failing-first regression tests, and obtain approval before advancing stages.

## 2. Test Levels & Design Techniques
- **Unit & Component (Stage 1):** ISTQB black-box/white-box techniques — Equivalence Partitioning (EP), Boundary Value Analysis (BVA), Decision Tables, and State Transition testing for UOM/SKU/date UDFs, ingestion coercion, True ATP, BOM recursion, 3-way AP math, and SHA-256 chain verification.
- **Data Quality & Chaos (Stage 2):** Seeded adversarial supplier datasets covering 20 corruption patterns evaluated against an independently calculated golden oracle (Precision, Recall, F1, false positives/negatives, discrepancy detection accuracy).
- **Usability & UX (Stage 3):** Nielsen's 10 heuristics + cognitive walkthrough across non-technical procurement/inventory/AP tasks (explicitly distinguishing heuristic evaluation from live human SUS studies).
- **End-to-End Business Workflows (Stage 4):** Complete Scenarios A–J from ingestion through SQL/UI state, audit ledger, and 6-sheet `.xlsx` export.
- **Performance & Scalability (Stage 5):** Reproducible timing, memory, and DB-size benchmarks from 1k to 1M rows across ingest, harmonization, SQL views, API latency, and export.
- **Reliability & Recovery (Stage 6):** Fault injection (corrupted inputs, invalid dates, failed overrides, simulated write exceptions, restarts, ledger tampering).
- **Security & Privacy (Stage 7):** OWASP ASVS / WSTG checks (SQL injection, DuckDB external file access, path traversal, Excel formula injection, upload limits, ZIP/XML bombs, CORS, auth, outbound network audit).
- **Compatibility & Installation (Stage 8):** Matrix of actually tested runtimes on this Windows host (Python `.venv`, CLI, FastAPI/SPA, Docker if available, browser engines; non-Windows/untested targets explicitly marked untested).
- **Accessibility (Stage 9):** WCAG 2.2 AA audit of React Cockpit components (keyboard navigation, ARIA labels, contrast tokens, focus management, table semantics, zoom/responsive layout).
- **Product & Business Validation (Stage 10):** Workflow time/error comparison methodology and structured interview guide (clearly separating analytical estimates from real-customer validation).

## 3. Tooling Selection
- **Primary Available:** `pytest` (9.2.0), `FastAPI TestClient` / `httpx` (0.29.0), `openpyxl`, `pdfplumber`, `tsc` (5.8.3), `mkdocs` (1.6.1), built-in browser automation subagent.
- **Optional / Install-If-Needed (Justified per Stage):** `pytest-cov` (Stage 1 coverage), `hypothesis` (Stage 1/2 property testing), `ruff` / `bandit` (Stage 7 static security), `@playwright/test` or `axe-core` (Stage 9 accessibility) — only installed if explicitly approved/needed.

## 4. Defect Management Protocol
Every confirmed defect receives a sequential ID (`BUG-001`, `BUG-002`, ...) tracked in `qa/BUG_REGISTER.md` with Severity (`P0`–`P3`), root cause, reproduction, fix, regression test, and post-fix retest status.
