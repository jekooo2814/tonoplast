# Stage 6 Report — Reliability & Recovery Testing

**Product:** Tonoplast Community (`v0.3.7`)  
**Audit Date:** 2026-12-20  
**Stage Status:** **PASS**  

---

## 1. Stage Objective

Verify Tonoplast's transactional atomicity, crash recovery, idempotency, rollback safety, disk-exhaustion resilience, audit chain tamper detection, and workspace persistence through fault injection and process-termination tests executed exclusively inside disposable temporary workspaces (`tmp_path`).

## 2. Scope

- **Persistence & Database Engine (`src/tonoplast/engine/client.py`):** `connect()`, `bootstrap_schema_and_data()`, `ensure_data_loaded()`, `ingest_table()`, `_log_audit_event()`, `approve_harmonization_override()`, `revert_planner_override()`, `reset_planner_overrides()`, `get_verified_audit_ledger()`, `export_reconciliation_workbook()`.
- **HTTP API (`src/tonoplast/api/server.py`):** `/ingest/{table}`, `/overrides`, `/overrides/{asn_line_id}`, `/overrides/reset`, `/audit`, `/export/reconciliation`, `/workspace/clear`, `/workspace/load-demo`.
- **Desktop Workspace Metadata (`src/tonoplast/desktop/workspaces.py`):** `create_workspace()`, `resolve_workspace_paths()`, `get_active_workspace_slug()`, `set_active_workspace_slug()`.

## 3. Methodology

1. Audited mutation sequences across `client.py`, `server.py`, and `workspaces.py`.
2. Authored fault-injection reproduction suite [`tests/test_stage6_reliability.py`](../tests/test_stage6_reliability.py) covering all 13 Stage 6 reliability dimensions:
   - Interrupted imports & mid-write `ENOSPC` disk exhaustion
   - Interrupted DuckDB writes inside `BEGIN / COMMIT` transactions
   - Failed approval operations during audit write
   - Invalid rollbacks (non-existent ID) & mid-SQL rollback/reset failures
   - Corrupted `.xlsx` byte streams mid-upload
   - Corrupted on-disk `.duckdb` files (both standard & same-stem `tonoplast.duckdb` attached pools)
   - Duplicate/replayed API `POST` & `DELETE` calls
   - Failed Excel exports
   - Hard OS process termination (`subprocess.Popen.kill()` / TerminateProcess) & cold restart
   - Desktop `workspace.json` / `active_workspace.json` JSON corruption recovery
   - SHA-256 audit ledger tampering (row-0 deletion + post-tamper event append)
3. Observed initial reproduction run (`task-1008`: `6 failed, 2 passed`), fixed confirmed defects (`BUG-023`–`BUG-027`), caught and fixed transaction-start error wrapping (`test_broken_connection_raises_explicit_errors`), and executed full regression & docs checks (`task-1057`).

---

## 4. Test Execution Summary (`tests/test_stage6_reliability.py`)

| Test Case | Dimensions Covered | Pre-Fix Result | Post-Fix Result |
| :--- | :--- | :---: | :---: |
| `test_s6_interrupted_import_and_disk_exhaustion_rollback_atomically` | Interrupted imports, `ENOSPC`, atomic CSV replace, zero `.tmp` residue | `FAIL` (`ENOSPC` escaped leaving DB updated & CSV stale) | **PASS** |
| `test_s6_interrupted_db_write_on_ingest_preserves_prior_state` | Interrupted DB writes (`NOT NULL` failure), transaction rollback | `PASS` | **PASS** |
| `test_s6_failed_approval_rolls_back_db_csv_and_audit_atomically` | Failed approval operations, DB + CSV + audit atomicity | `FAIL` (override left committed in DB/CSV without audit log) | **PASS** |
| `test_s6_invalid_and_failed_rollback_keeps_db_csv_audit_consistent` | Invalid rollback, mid-`DELETE` DB failure in `revert` & `reset` | `FAIL` (memory/CSV wiped & false `OVERRIDE_REVERTED` logged) | **PASS** |
| `test_s6_corrupted_duckdb_quarantined_and_recovered_from_csvs` | Application crash / `.duckdb` corruption (direct & attached `tonoplast.duckdb`) | `FAIL` (`DatabaseBootstrapError`, workspace bricked) | **PASS** |
| `test_s6_corrupted_upload_and_duplicate_api_requests_and_failed_export` | Truncated XLSX upload, duplicate ingest/approve/revert idempotency, failed export HTTP 500 JSON | `FAIL` (test summary key path; verified post-fix `server.py` handlers) | **PASS** |
| `test_s6_ledger_row0_deletion_prevents_event_id_collision_on_next_event` | Ledger tampering, row deletion, SHA-256 verification, sequence monotonicity | `FAIL` (`AUD-...-0002` overwritten in-place) | **PASS** |
| `test_s6_real_subprocess_crash_restart_and_corrupt_workspace_metadata_recovery` | Real subprocess `kill()`, cold restart persistence, corrupt `workspace.json` / `active_workspace.json` | `PASS` | **PASS** |

---

## 5. Defects Discovered & Fixed (`BUG-023` – `BUG-027`)

1. **`BUG-023` (P1) — Non-atomic `ingest_table()` splits DB commit and in-place CSV persistence:**
   - *Fix (`client.py`):* Added `_stage_temp_csv()`, `_commit_temp_file()`, and `_cleanup_temp_file()`. `ingest_table()` now loads DuckDB inside `BEGIN TRANSACTION`, stages the temp CSV before `COMMIT`, and atomically swaps via `os.replace()` afterward; any DB or disk failure triggers `ROLLBACK` and `.tmp` cleanup.
2. **`BUG-024` (P1) — `approve_harmonization_override()` & `_log_audit_event()` commit DB/CSV overrides before audit completion:**
   - *Fix (`client.py`):* Unified override/audit persistence into transactional `_apply_override_and_audit()` inside `BEGIN TRANSACTION ... COMMIT` (handling `BEGIN TRANSACTION` connection failures via `DatabaseWriteError`), staging both CSVs before commit so audit failure rolls back the override across DuckDB, memory, and disk.
3. **`BUG-025` (P1) — `revert_planner_override()` & `reset_planner_overrides()` destroy memory/CSV and log audit events before DuckDB `DELETE`; missing `server.py` exception handlers:**
   - *Fix (`client.py`, `server.py`):* Routed both methods through `_apply_override_and_audit()` (DB `DELETE` + audit stage before `COMMIT` + atomic `os.replace()`); added structured HTTP `500` `HTTPException` mappings on `/overrides/{asn_line_id}`, `/overrides/reset`, and `/export/reconciliation`.
4. **`BUG-026` (P1) — Corrupted `.duckdb` database file on disk permanently bricks workspace startup:**
   - *Fix (`client.py`):* Added `_is_duckdb_corrupt_error()` and `_quarantine_corrupt_duckdb()` inside `connect()` (handling both standalone and `ATTACH` same-stem `tonoplast.duckdb` connections). Corrupted `.duckdb` and `.wal` files are quarantined to `.corrupt.<timestamp>.bak` and cleanly rebuilt from intact workspace CSVs.
5. **`BUG-027` (P2) — `_log_audit_event()` sequence generator collides on `event_id` after row-0 ledger deletion tamper (+ non-atomic metadata writes):**
   - *Fix (`client.py`, `workspaces.py`):* `_log_audit_event()` now scans existing `event_id` numeric suffixes and assigns `next_seq = max(len(audit_df), max_seq) + 1`; added `_atomic_write_text()` in `workspaces.py` for `workspace.json` and `active_workspace.json`.

---

## 6. Post-Fix Verification & Remaining Risks

- **Stage 6 Suite:** `.\.venv\Scripts\python.exe -m pytest tests/test_stage6_reliability.py -v` -> **`8 passed, 0 failed`** (`13.92s`).
- **Full Pytest Suite:** `.\.venv\Scripts\python.exe -m pytest -v` (`task-1057`) -> **`113 passed, 0 failed`** (`91.77s`, 1 httpx deprecation warning).
- **Documentation Check:** `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> **exit `0`** (`0.61s`).
- **Remaining Operational Risks / Limitations:**
  - `load_demo_dataset()` and `clear_workspace()` regenerate/unlink CSVs directly without a cross-file snapshot backup (intentional explicit destructive workspace actions gated by `ConfirmModal` from Stage 3).
  - Concurrent `os.replace` across multiple OS processes sharing the same `data_dir` without unified launcher is still discouraged per single-process architecture (`_is_duckdb_lock_error` reports clear guidance).
- **Stage Exit Decision:** **PASS** — Atomicity, transaction rollback, `ENOSPC`/disk-full resilience, corrupt `.duckdb` recovery, process-kill restart recovery, duplicate request idempotency, and audit chain integrity all verified. Awaiting user approval to begin **Stage 7 — Security and Privacy**.
