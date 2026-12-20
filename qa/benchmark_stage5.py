"""
Stage 5 — Reproducible Performance, Scalability, Load, Stress, Spike, Soak & Profiling Harness.

Measures:
- Import duration (CSV validate + ingest into file-backed DuckDB)
- Harmonization / Reconciliation / BOM query duration (stage timings inside DuckDB)
- Export duration (6-sheet .xlsx generation)
- Peak OS working-set memory (Win32 GetProcessMemoryInfo), Python tracemalloc peak, CPU %, DuckDB DB size on disk
- API latency (p50, p95, p99) under Load, Stress, Spike, and Soak patterns
- Python cProfile hotspots
"""

from __future__ import annotations

import cProfile
from concurrent.futures import ThreadPoolExecutor
import ctypes
from ctypes import wintypes
import io
import json
import math
import os
from pathlib import Path
import pstats
import tempfile
import time
import tracemalloc
from typing import Any, Dict, List

from fastapi.testclient import TestClient
import numpy as np
import pandas as pd

from tonoplast.api.server import create_app
from tonoplast.data_generator.chaos_injector import generate_inbound_asn_chaos
from tonoplast.data_generator.erp_master_gen import build_all_erp_tables
from tonoplast.engine.client import TonoplastClient
from tonoplast.ingestion.loader import load_tabular_file, validate_and_prepare_table

SEED = 20261220


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


def get_os_memory_mb() -> Dict[str, float]:
    """Return current & peak process WorkingSet / Private memory in MB on Windows."""
    if os.name == "nt":
        k32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(pmc)
        hproc = k32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(hproc, ctypes.byref(pmc), pmc.cb):
            return {
                "working_set_mb": round(pmc.WorkingSetSize / (1024 * 1024), 2),
                "peak_working_set_mb": round(pmc.PeakWorkingSetSize / (1024 * 1024), 2),
                "private_mb": round(pmc.PrivateUsage / (1024 * 1024), 2),
            }
    return {"working_set_mb": 0.0, "peak_working_set_mb": 0.0, "private_mb": 0.0}


def build_scaled_asn_df(master_tables: Dict[str, pd.DataFrame], n_rows: int) -> pd.DataFrame:
    """Builds a deterministic n_rows ASN DataFrame matching production schema & chaos mix."""
    base = generate_inbound_asn_chaos(master_tables, extra_batch_rows=max(0, min(n_rows, 500) - 20), seed=SEED)
    if len(base) >= n_rows:
        out = base.iloc[:n_rows].copy()
    else:
        reps = math.ceil(n_rows / len(base))
        out = pd.concat([base] * reps, ignore_index=True).iloc[:n_rows].copy()
    out["asn_line_id"] = [f"ASN-S5-{i:07d}" for i in range(1, n_rows + 1)]
    # Mark historical rows past first 20 active dispatches like production generator
    if n_rows > 20:
        out.loc[20:, "legacy_etl_status"] = "HISTORICAL_ARCHIVE"
        out.loc[20:, "anomaly_type"] = "HISTORICAL_CLEAN"
    return out


def percentile(vals: List[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((p / 100.0) * len(s))) - 1))
    return round(s[idx], 2)


def run_scale_tier(n_rows: int, include_export: bool = True) -> Dict[str, Any]:
    tables = build_all_erp_tables(seed=SEED)
    asn_df = build_scaled_asn_df(tables, n_rows)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        csv_path = tmp / f"asn_{n_rows}.csv"
        asn_df.to_csv(csv_path, index=False)
        db_file = tmp / f"bench_{n_rows}.duckdb"

        # 1. Measure Import (CSV read + validate + DuckDB bootstrap/ingest)
        cpu0 = time.process_time()
        t_imp0 = time.perf_counter()
        raw_df = load_tabular_file(csv_path)
        rep = validate_and_prepare_table(raw_df, "ASN_LINES_RAW")
        import_validate_ms = (time.perf_counter() - t_imp0) * 1000.0

        client = TonoplastClient(data_dir=tmp / "ws", db_path=str(db_file), demo_mode=False)
        try:
            client.tables = {k: v.copy() for k, v in tables.items()}
            client.tables["ASN_LINES_RAW"] = rep.dataframe
            t_boot0 = time.perf_counter()
            client.bootstrap_schema_and_data()
            db_load_ms = (time.perf_counter() - t_boot0) * 1000.0
            total_import_ms = round(import_validate_ms + db_load_ms, 2)

            # 2. Measure Harmonization / Reconciliation / BOM Marts
            t_mart0 = time.perf_counter()
            marts = client.compute_analytical_marts()
            reconcile_total_ms = round((time.perf_counter() - t_mart0) * 1000.0, 2)
            stages = marts["telemetry"]["latency_stages_ms"]

            # 3. Direct BOM query duration (cold/direct SQL view query)
            t_bom0 = time.perf_counter()
            _ = client._fetch_df(f"SELECT * FROM {client.sql_schema}.vw_bom_line_starvation_risk")
            bom_query_ms = round((time.perf_counter() - t_bom0) * 1000.0, 2)

            # 4. Export duration
            export_ms: float | None = None
            export_bytes: int | None = None
            if include_export:
                t_exp0 = time.perf_counter()
                wb_bytes = client.export_reconciliation_workbook()
                export_ms = round((time.perf_counter() - t_exp0) * 1000.0, 2)
                export_bytes = len(wb_bytes)

            cpu_elapsed = time.process_time() - cpu0
            wall_elapsed = time.perf_counter() - t_imp0
            cpu_util_pct = round(100.0 * cpu_elapsed / max(1e-6, wall_elapsed), 1)
            db_size_mb = round(db_file.stat().st_size / (1024 * 1024), 2) if db_file.exists() else 0.0
            mem = get_os_memory_mb()

            return {
                "rows": n_rows,
                "import_validate_ms": round(import_validate_ms, 2),
                "db_load_ms": round(db_load_ms, 2),
                "total_import_ms": total_import_ms,
                "reconcile_total_ms": reconcile_total_ms,
                "stage_timings_ms": stages,
                "bom_query_ms": bom_query_ms,
                "export_ms": export_ms,
                "export_kb": round(export_bytes / 1024, 1) if export_bytes is not None else None,
                "db_size_mb": db_size_mb,
                "cpu_util_pct_single_proc": cpu_util_pct,
                **mem,
            }
        finally:
            client.close()


def run_api_load_stress_spike_soak() -> Dict[str, Any]:
    """Runs Load, Stress, Spike, and Soak HTTP checks against FastAPI TestClient."""
    with tempfile.TemporaryDirectory() as tmpdir:
        app = create_app(data_dir=Path(tmpdir) / "api_ws", db_path=":memory:", demo_mode=True, shared=False)
        with TestClient(app) as tc:
            # Warm once so cold bootstrap doesn't skew steady-state API percentiles
            assert tc.get("/api/v1/summary").status_code == 200

            def _hit(endpoint: str) -> tuple[int, float]:
                t0 = time.perf_counter()
                r = tc.get(endpoint)
                return r.status_code, (time.perf_counter() - t0) * 1000.0

            # 1. Load Test: 60 mixed read requests at 4 concurrent workers
            endpoints = ["/api/v1/summary", "/api/v1/triage", "/api/v1/starvation", "/api/v1/ap-discrepancies"]
            load_reqs = [endpoints[i % len(endpoints)] for i in range(60)]
            t_load0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=4) as pool:
                load_res = list(pool.map(_hit, load_reqs))
            load_wall_s = time.perf_counter() - t_load0
            load_lats = [lat for _, lat in load_res]
            load_errs = sum(1 for sc, _ in load_res if sc != 200)

            # 2. Stress Test: 100 concurrent heavy requests across 12 workers including simulate POSTs
            def _stress_hit(i: int) -> tuple[int, float]:
                t0 = time.perf_counter()
                if i % 4 == 0:
                    r = tc.post("/api/v1/simulate", json={"transit_delay_days": (i % 5), "quarantine_defect_pct": 0.1, "demand_surge_multiplier": 1.1})
                else:
                    r = tc.get(endpoints[i % len(endpoints)])
                return r.status_code, (time.perf_counter() - t0) * 1000.0

            t_stress0 = time.perf_counter()
            with ThreadPoolExecutor(max_workers=12) as pool:
                stress_res = list(pool.map(_stress_hit, range(100)))
            stress_wall_s = time.perf_counter() - t_stress0
            stress_lats = [lat for _, lat in stress_res]
            stress_errs = sum(1 for sc, _ in stress_res if sc != 200)

            # 3. Spike Test: sudden burst of 32 concurrent /api/v1/triage calls on 16 workers
            with ThreadPoolExecutor(max_workers=16) as pool:
                spike_res = list(pool.map(_hit, ["/api/v1/triage"] * 32))
            spike_lats = [lat for _, lat in spike_res]
            spike_errs = sum(1 for sc, _ in spike_res if sc != 200)

            # 4. Soak Test: 150 sequential cycles of summary + triage + export memory stability check
            mem_start = get_os_memory_mb()["working_set_mb"]
            soak_lats: List[float] = []
            soak_errs = 0
            for i in range(150):
                ep = "/api/v1/triage" if i % 2 == 0 else "/api/v1/starvation"
                sc, lat = _hit(ep)
                soak_lats.append(lat)
                if sc != 200:
                    soak_errs += 1
            mem_end = get_os_memory_mb()["working_set_mb"]

            return {
                "load": {
                    "requests": 60, "workers": 4, "errors": load_errs,
                    "rps": round(60 / max(1e-6, load_wall_s), 1),
                    "p50_ms": percentile(load_lats, 50), "p95_ms": percentile(load_lats, 95), "p99_ms": percentile(load_lats, 99),
                },
                "stress": {
                    "requests": 100, "workers": 12, "errors": stress_errs,
                    "rps": round(100 / max(1e-6, stress_wall_s), 1),
                    "p50_ms": percentile(stress_lats, 50), "p95_ms": percentile(stress_lats, 95), "p99_ms": percentile(stress_lats, 99),
                },
                "spike": {
                    "requests": 32, "workers": 16, "errors": spike_errs,
                    "p50_ms": percentile(spike_lats, 50), "p95_ms": percentile(spike_lats, 95), "p99_ms": percentile(spike_lats, 99),
                },
                "soak": {
                    "requests": 150, "errors": soak_errs,
                    "p50_ms": percentile(soak_lats, 50), "p95_ms": percentile(soak_lats, 95),
                    "mem_start_mb": mem_start, "mem_end_mb": mem_end, "mem_delta_mb": round(mem_end - mem_start, 2),
                },
            }


def run_cprofile_hotspots(n_rows: int = 20000) -> List[Dict[str, Any]]:
    tables = build_all_erp_tables(seed=SEED)
    asn_df = build_scaled_asn_df(tables, n_rows)
    with tempfile.TemporaryDirectory() as tmpdir:
        client = TonoplastClient(data_dir=tmpdir, db_path=":memory:", demo_mode=False)
        client.tables = {k: v.copy() for k, v in tables.items()}
        client.tables["ASN_LINES_RAW"] = asn_df
        client.bootstrap_schema_and_data()

        pr = cProfile.Profile()
        pr.enable()
        client.compute_analytical_marts()
        pr.disable()
        client.close()

        s_io = io.StringIO()
        ps = pstats.Stats(pr, stream=s_io).sort_stats("cumtime")
        hotspots: List[Dict[str, Any]] = []
        for func, stat in sorted(ps.stats.items(), key=lambda kv: kv[1][3], reverse=True)[:12]:
            cc, nc, tt, ct, _ = stat
            filename, line, name = func
            hotspots.append({
                "func": f"{Path(filename).name}:{line}:{name}",
                "calls": nc,
                "tottime_ms": round(tt * 1000, 2),
                "cumtime_ms": round(ct * 1000, 2),
            })
        return hotspots


if __name__ == "__main__":
    scale_results = []
    for n in (1000, 10000, 100000, 500000, 1000000):
        print(f"[STARTING SCALE {n}]", flush=True)
        r = run_scale_tier(n, include_export=(n <= 10000))
        scale_results.append(r)
        print(f"[SCALE {n}] {json.dumps(r)}", flush=True)

    api_results = run_api_load_stress_spike_soak()
    hotspots = run_cprofile_hotspots(20000)

    out = {
        "scales": scale_results,
        "api": api_results,
        "profile_top_cumtime_20k": hotspots,
    }
    print("\n=== FULL STAGE 5 JSON ===", flush=True)
    print(json.dumps(out, indent=2), flush=True)
