# Stage 7 Report — Security & Privacy Testing

**Product:** Tonoplast Community (`v0.3.7`)  
**Audit Date:** 2026-12-20  
**References:** OWASP ASVS v4.0 (V1, V4, V5, V12, V13, V14) & OWASP WSTG  
**Stage Status:** **PASS**  

---

## 1. Stage Objective

Independently audit and exploit-test Tonoplast against OWASP ASVS and WSTG security controls — covering SQL injection, local file read (`LFI`) via DuckDB, path traversal, malicious filenames, XLSX ZIP/XXE bombs, Excel formula injection, oversized uploads, CORS, API auth, sensitive logging, dependency integrity, and external network telemetry to verify the local-first privacy claim.

## 2. Scope & Inspection Coverage

- **REST API & Web Host (`src/tonoplast/api/server.py`):** `/api/v1/sql/query`, `/api/v1/ingest/*`, `/api/v1/overrides*`, `/api/v1/workspace/*`, `/api/v1/export/reconciliation`, CORS middleware, `TONOPLAST_API_KEY` verification, `AuthProvider` enforcement, bounded multipart upload reader, SPA path confinement.
- **DuckDB Engine & Exporter (`src/tonoplast/engine/client.py`):** `TonoplastClient.__init__` schema validation, `_open_duckdb_connection()` external access confinement, parameterized queries, `_excel_safe_df()` workbook exporter.
- **Ingestion Parser (`src/tonoplast/ingestion/loader.py`):** `_validate_excel_zip_safety()`, ZIP decompression bounds, XML `<!ENTITY` blocking, CSV fallback encoding handling.
- **Desktop Updater & Launcher (`src/tonoplast/desktop/updater.py`, `launcher.py`, `workspaces.py`):** Outbound HTTPS allowlist (`ALLOWED_DOWNLOAD_HOSTS`), SHA-256 verification, offline opt-out, workspace slug sanitization, loopback-only server readiness polling.
- **Frontend SPA (`frontend/index.html`, `frontend/src/`):** Static source scan for external CDNs/fonts/analytics and DOM XSS sinks (`dangerouslySetInnerHTML`, `innerHTML`, `eval`).

---

## 3. Methodology & Exploit Suite

1. Inspected source code and ran automated pattern scans across `src/tonoplast/**/*.py` and `frontend/src/**/*` for unsafe sinks (`eval`, `exec`, `shell=True`, `yaml.load`, `pickle`, `innerHTML`, hardcoded credentials, outbound URLs).
2. Authored exploit reproduction suite [`tests/test_stage7_security.py`](../tests/test_stage7_security.py) (no production or real customer data touched; disposable `tmp_path` test workspaces only).
3. Observed initial exploit reproduction (`4 failed, 2 passed`), remediated 4 security vulnerabilities (`BUG-028`–`BUG-031`), caught and preserved `HTTP 422` semantics on corrupt/truncated `.xlsx` files (`test_s2_chaos_ingestion_files_semicolon_banner_duplicate_pk_and_corrupt`), and executed the full regression, `pip check`, and `mkdocs` checks.
4. **Dependency / SAST Tool Availability:** `.venv\Scripts\python.exe -m pip check` succeeded (`No broken requirements found`). `bandit` and `pip-audit` are not installed in `.venv` (and online vulnerability DB access is unavailable inside the offline sandbox); therefore dependency CVE scanning via an external CVE database remains unexecuted and is explicitly disclosed rather than fabricated.

---

## 4. Security Verification Matrix

| Security Area (OWASP Ref) | Test / Audit Check | Pre-Fix Result | Post-Fix Result |
| :--- | :--- | :---: | :---: |
| **SQL Injection & DuckDB LFI** (`WSTG-INPV-05`, `ASVS V5`) | `read_text()`, `read_csv_auto()`, `read_blob()`, `glob()`, `duckdb_secrets()`, `current_setting()`, `getenv()`, `CALL`, multi-statement `;` via `/api/v1/sql/query` + engine `enable_external_access = false` | **VULNERABLE** (`read_text` returned host file contents with HTTP `200`) | **PASS** (Blocked with HTTP `400` + DuckDB engine rejects directly) |
| **Schema Identifier Injection** (`ASVS V5.3.4`) | `TonoplastClient(schema="tonoplast; DROP TABLE users--")` | **VULNERABLE** (Accepted unsanitized schema string) | **PASS** (`ValueError` via `_VALID_SCHEMA_RE`) |
| **Excel Formula / CSV Injection** (`WSTG-INPV-14`) | Leading `=`, `+`, `-`, `@`, `\t`, `\r` supplier SKU & carrier payloads exported to `.xlsx` | **VULNERABLE** (`=1+1`, `=CMD|...` exported unescaped) | **PASS** (Escaped with leading `'` in `ExcelWriter` string cells; numeric floats preserved) |
| **ZIP Bombs & XXE** (`ASVS V5.2`, `V12.2`) | Deflated 160 MB `.xlsx` bomb (< 2 MB wire) & `<!ENTITY xxe SYSTEM ...>` payload | **VULNERABLE** (Passed straight to `openpyxl`/`pd.read_excel`) | **PASS** (Rejected before `openpyxl` load; corrupt `BadZipFile` preserves HTTP `422`) |
| **Path Traversal & Filenames** (`WSTG-ATHZ-01`) | `../../Windows/System32` workspace slug, `../../etc/passwd.csv` upload filename, `/../../../pyproject.toml` SPA route | `PASS` | **PASS** (`sanitize_workspace_slug`, `is_relative_to`, no host path use of `file.filename`) |
| **Oversized Uploads** (`ASVS V12.1`) | Streaming chunk counter (`_read_bounded_upload`) past `max_upload_mb` | `PASS` | **PASS** (`HTTP 413` early abort) |
| **CORS & API Auth** (`ASVS V2`, `V4`, `V14.5`) | Unset CORS denies cross-origin `Origin`; `TONOPLAST_API_KEY` enforces `401` on `/api/v1/*` w/ constant-time `hmac.compare_digest` | `PASS` | **PASS** |
| **Local-First Privacy** (`Network Audit`) | Guarded `socket.create_connection` & `urllib.request.urlopen` during full API ingest/marts/simulate/export workflow | `PASS` | **PASS** (`0` non-loopback network calls; zero third-party telemetry/CDNs in backend or SPA) |
| **Sensitive Logging & Unsafe Sinks** | Source scan (`innerHTML`, `dangerouslySetInnerHTML`, `eval`, `exec`, `pickle`, `yaml.load`, `shell=True`) | `PASS` | **PASS** (`0` unsafe sinks; subprocesses use argument lists `# noqa: S603`) |

---

## 5. Vulnerabilities Confirmed & Remediated (`BUG-028` – `BUG-031`)

1. **`BUG-028` (P0) — Spreadsheet Formula Injection in Exported `.xlsx` Workbooks:**
   - *Fix ([client.py](../src/tonoplast/engine/client.py)):* Updated `_excel_safe_df()` with `_escape_excel_formula()` to prefix `'` on string cells beginning with `=`, `+`, `-`, `@`, `\t`, `\r` (or trimmed `=`, `+`, `@`), while preserving numeric column types intact.
2. **`BUG-029` (P0) — Arbitrary Local File Read (`LFI`) & Multi-Statement Execution via `/api/v1/sql/query`:**
   - *Fix ([server.py](../src/tonoplast/api/server.py), [client.py](../src/tonoplast/engine/client.py)):* Blocked file/external/secret/config DuckDB table functions (`read_text`, `read_csv*`, `read_parquet`, `read_json*`, `read_ndjson*`, `read_blob`, `read_xlsx`, `*_scan`, `glob`, `duckdb_secrets`, `current_setting`, `getenv`, `CALL`, `EXPORT`, `IMPORT`, `LOAD`, `INSTALL`, `CHECKPOINT`, `VACUUM`, `FORCE`), blocked multi-statement `;` outside quotes via `_contains_semicolon_outside_quotes()`, AND enforced `SET enable_external_access = false` at DuckDB connection initialization after `ATTACH`.
3. **`BUG-030` (P1) — `.xlsx` / `.xlsm` ZIP Decompression Bomb & XML Entity (`<!ENTITY`) DoS Risk:**
   - *Fix ([loader.py](../src/tonoplast/ingestion/loader.py)):* Added `_validate_excel_zip_safety()` checking per-entry size (`120 MB`), total uncompressed size (`200 MB`), expansion ratio (`>100:1` past `10 MB`), and XML `<!ENTITY` declarations prior to invoking `openpyxl` or `pd.read_excel`, while preserving `zipfile.BadZipFile` propagation so corrupt/truncated ZIPs still map to HTTP `422`.
4. **`BUG-031` (P2) — Unvalidated `schema` SQL Identifier Interpolation:**
   - *Fix ([client.py](../src/tonoplast/engine/client.py)):* Added strict `_VALID_SCHEMA_RE` (`^[A-Za-z_][A-Za-z0-9_]{0,63}$`) validation in `TonoplastClient.__init__()`.

---

## 6. Post-Fix Verification & Remaining Security Caveats

- **Stage 7 Security Suite:** `.\.venv\Scripts\python.exe -m pytest tests/test_stage7_security.py -v` -> **`6 passed, 0 failed`** (`7.65s`).
- **Dependency Consistency Check:** `.\.venv\Scripts\python.exe -m pip check` -> **`No broken requirements found`**.
- **Full Pytest Suite:** `.\.venv\Scripts\python.exe -m pytest -v` (`task-1136`) -> **`119 passed, 0 failed`** (`100.02s`, 1 httpx deprecation warning).
- **Documentation Check:** `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> **exit `0`** (`0.75s`).
- **Remaining Security Caveats / Recommendations:**
  - **Authentication off by default for local ease-of-use:** When `TONOPLAST_API_KEY` is unset, `/api/v1/*` routes allow unauthenticated local callers; production or shared-network deployments must set `TONOPLAST_API_KEY` and restrict host binding / `TONOPLAST_CORS_ORIGINS`.
  - **Offline Dependency CVE Audit Pending:** `pip-audit` and `bandit` are not installed in `.venv` and require an online vulnerability index; schedule `pip-audit` in CI with internet access before release packaging.
- **Stage Exit Decision:** **PASS** — Exploitable LFI, multi-statement SQL stacking, Excel formula injection, ZIP/XXE bombs, and schema injection are fixed and regression-tested; the local-first privacy claim (zero unexpected external network calls during normal execution) is empirically verified. Awaiting user approval to begin **Stage 8 — Compatibility and Installation**.
