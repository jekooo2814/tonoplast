# Stage 8 Report — Compatibility & Installation Testing

**Product:** Tonoplast Community (`v0.3.7`)  
**Audit Date:** 2026-12-20  
**Tested Host Environment:** Windows 11 Pro (`Windows-11-10.0.26300-SP0`, `AMD64`, `16` logical CPUs, Python `3.12.6`, Node `npm` / `Vite 6.4.6`)  
**Stage Status:** **CONDITIONAL PASS** *(Verified across Windows Python `3.12.6`, wheel/sdist lifecycle, encodings, locales, missing extras, Chromium WebView, and low-memory `128 MB` config; native Linux, macOS, Docker daemon, and Python `3.11` remain untested on this offline Windows host.)*

---

## 1. Stage Objective

Verify packaging, installation, upgrade, uninstall, reinstallation, dependency integrity, optional extra degradation, file encodings, locale/currency/console encoding resilience, frontend build compatibility, browser runtime coverage, and low-memory resource bounds — strictly reporting only actually tested environments.

## 2. Environment Compatibility Matrix (Verified vs. Untested Scope)

| Environment / Target | Method Executed | Status on Host | Notes |
| :--- | :--- | :---: | :--- |
| **Windows 11 (`AMD64`) + Python `3.12.6`** | Full `pytest` suite (`124` tests), wheel build, isolated venv lifecycle, CLI, API, Chromium UI | **TESTED — PASS** | Primary runtime verified end-to-end |
| **Python Wheel & Source Packaging (`pyproject.toml`)** | `python -m build --no-isolation --skip-dependency-check --wheel --sdist` -> `tonoplast-0.3.7-py3-none-any.whl` (`45` files) + `.tar.gz` | **TESTED — PASS** | SQL, YAML, PNG, and `web_dist` JS/CSS/HTML verified inside wheel (`wheel` CLI pkg not preinstalled; setuptools deprecation warnings for `project.license` TOML table logged) |
| **Fresh Install -> Upgrade -> Uninstall -> Reinstall** | Disposable temp virtualenv (`tonoplast.exe --version`, `tonoplast.exe audit --demo`, `pip install --force-reinstall`, `pip uninstall -y`, reinstall) | **TESTED — PASS** | `EXIT_AUDIT=0` (`DUCKDB_EMBEDDED`, `498` ASNs), `EXIT_UPGRADE=0`, `UNINSTALL_IMPORT_EXIT=None`, `EXIT_REINSTALL=0` |
| **CLI (`tonoplast`) & API (`uvicorn`/FastAPI)** | Live endpoints (`8016`/`8017` Stage 3), `TestClient`, subprocess CLI `--json` | **TESTED — PASS** | `0` console/HTTP 500 errors |
| **React Frontend (`frontend/` -> `web_dist/`)** | `npx.cmd tsc --noEmit`, `npm.cmd run build` (`vite v6.4.6`) | **TESTED — PASS** | Clean TypeScript compile + `3.52s` Vite build |
| **Browser Engine (Chromium / Edge WebView)** | Live interactive Chromium browser subagent walkthroughs (`Stage 3`) | **TESTED — PASS** | Tested desktop-sized viewport; Safari/Firefox not available in sandbox |
| **Linux (`ubuntu-latest` / Python `3.11`–`3.12`)** | Static inspection of `.github/workflows/ci.yml`; WSL returned `Wsl/E_ACCESSDENIED` | **NOT EXECUTED LOCALLY** | CI workflow configured; unverified on bare metal in this offline run |
| **macOS (`macos-latest` / `.dmg` / `.app`)** | Static inspection of `.github/workflows/release-desktop.yml` | **NOT EXECUTED LOCALLY** | No macOS hardware/runner available |
| **Docker Deployment (`Dockerfile`)** | Static inspection of `Dockerfile`; `docker version` failed (`docker_engine` pipe unavailable) | **NOT EXECUTED LOCALLY** | Non-root `tonoplast` user & `/app/data` permissions reviewed; live container build blocked |

---

## 3. Compatibility Dimension Checks (`tests/test_stage8_compatibility.py`)

| Compatibility Scenario | Observed Behavior Pre-Fix | Observed Behavior Post-Fix | Status |
| :--- | :--- | :--- | :---: |
| **CSV/TSV File Encodings (`UTF-8`, `UTF-8-SIG`, `UTF-16` LE BOM, `UTF-16-BE`, `Latin-1`)** | `UTF-16` BOM and BOM-less `UTF-16-BE` silently fell through to `latin-1`, garbling headers (`ÿþp\x00o\x00...` / `\x00p\x00o...`) | `_detect_bom_encodings()` detects BOMs (`utf-16`, `utf-32`) and even/odd NUL-byte UTF-16 (`utf-16-be`, `utf-16-le`); all 5 encodings preserve `00451` and `Müller` cleanly | **PASS** |
| **Missing `pdfplumber` Optional Extra** | Returns explicit `ValueError("... tonoplast[pdf]")`; CSV/XLSX unaffected | Preserved (`test_s8_missing_optional_pdfplumber_fails_cleanly_while_core_works`) | **PASS** |
| **Missing `pywebview` Desktop Extra** | `launch_desktop()` falls back cleanly to system browser (`webbrowser.open`) returning exit `0` | Preserved (`test_s8_missing_optional_pywebview_falls_back_to_browser`) | **PASS** |
| **Locale / Currency / Timezone / `PYTHONIOENCODING=ascii`** | CLI `audit --demo` with `TONOPLAST_CURRENCY_CODE=EUR` + `Europe/Berlin` + `eu` number format succeeds cleanly under strict ASCII console | **PASS** (`exit 0`, valid JSON & `.xlsx`) | **PASS** |
| **Low-Memory Execution (`128 MB` RAM cap)** | `SET memory_limit = '128MB'` with default 16 CPU threads raised DuckDB `OutOfMemoryException` (`122.2 MiB/122.0 MiB used`) | Documented multi-thread buffer pool floor (`~122 MiB` on 16 threads); added `TONOPLAST_DUCKDB_THREADS` + `TONOPLAST_DUCKDB_MEMORY_LIMIT`; passes cleanly with `threads=1` & `128MB` | **PASS** |
| **Dependency Conflicts** | `pip check` clean; `.venv` satisfied `pyproject.toml` constraints | `No broken requirements found` | **PASS** |

---

## 4. Compatibility Defects Confirmed & Fixed (`BUG-032` – `BUG-033`)

1. **`BUG-032` (P1) — UTF-16 (LE/BE, BOM & BOM-less) CSV/TSV files silently garbled by `latin-1` fallback:**
   - *Fix ([loader.py](../src/tonoplast/ingestion/loader.py)):* Added `_detect_bom_encodings()` prior to `latin-1` in `_read_csv_with_fallback()`, detecting UTF-32/UTF-16 BOMs (`\xff\xfe`, `\xfe\xff`) and BOM-less even/odd NUL-byte alternation (`utf-16-be`, `utf-16-le`).
2. **`BUG-033` (P2) — Default multi-thread DuckDB buffer pool exceeds `128 MB` low-memory caps on 16-core hosts:**
   - *Fix ([client.py](../src/tonoplast/engine/client.py)):* Added `_apply_duckdb_runtime_settings()` honoring validated `TONOPLAST_DUCKDB_THREADS` (`1..64`) and `TONOPLAST_DUCKDB_MEMORY_LIMIT` (`KB|MB|GB|TB|KiB|MiB|GiB|TiB`) at connection setup, enabling clean low-memory operation (`threads=1`, `memory_limit=128MB`).

---

## 5. Verification Results & Packaging Notes

- **Stage 8 Compatibility Suite:** `.\.venv\Scripts\python.exe -m pytest tests/test_stage8_compatibility.py -v` -> **`5 passed, 0 failed`** (`11.28s`).
- **Full Pytest Suite:** `.\.venv\Scripts\python.exe -m pytest -v` (`task-1209`) -> **`124 passed, 0 failed`** (`119.32s`, 1 httpx deprecation warning).
- **Frontend Compile & Build:** `npx.cmd tsc --noEmit && npm.cmd run build` -> exit `0` (`vite v6.4.6`, built in `3.52s`, `367.49 kB` JS / `36.02 kB` CSS / `0.54 kB` HTML).
- **Documentation Strict Check:** `.\.venv\Scripts\python.exe -m mkdocs build --strict` -> exit `0` (`0.76s`).
- **Packaging Observation:** `pyproject.toml` triggers `setuptools` deprecation warnings for `project.license` table and `License :: OSI Approved :: MIT License` classifier (forward-looking maintenance item before Feb 2027).
- **Stage Exit Decision:** **CONDITIONAL PASS** — Windows Python `3.12.6`, packaging lifecycle, encodings, locales, optional dependency fallbacks, low-memory tuning, React build, and Chromium browser runtime all verified cleanly; native Linux, macOS, Firefox/Safari, and live Docker container runs were unavailable in the offline Windows sandbox and remain marked untested. Awaiting user approval to begin **Stage 9 — Accessibility Testing**.
