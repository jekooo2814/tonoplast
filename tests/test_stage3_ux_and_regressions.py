"""
Stage 3 Regression Tests — Simulation Concurrency Safety & Cockpit Bundle Verification.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from tonoplast.api.server import create_app


def test_s3_concurrent_simulate_requests_never_raise_500(tmp_path: Path) -> None:
    """BUG-018 regression: parallel /api/v1/simulate requests share _DUCKDB_LOCK cleanly without 500."""
    app = create_app(data_dir=tmp_path / "sim_ws", db_path=":memory:", demo_mode=True, shared=False)
    with TestClient(app) as tc:
        # Warm baseline first, then fire overlapping baseline + preset simulations concurrently
        r_init = tc.post("/api/v1/simulate", json={"transit_delay_days": 0, "quarantine_defect_pct": 0.0, "demand_surge_multiplier": 1.0})
        assert r_init.status_code == 200

        payloads = [
            {"transit_delay_days": 0, "quarantine_defect_pct": 0.0, "demand_surge_multiplier": 1.0},
            {"transit_delay_days": 3, "quarantine_defect_pct": 0.05, "demand_surge_multiplier": 1.0},
            {"transit_delay_days": 1, "quarantine_defect_pct": 0.35, "demand_surge_multiplier": 1.0},
            {"transit_delay_days": 2, "quarantine_defect_pct": 0.15, "demand_surge_multiplier": 1.35},
            {"transit_delay_days": 5, "quarantine_defect_pct": 0.10, "demand_surge_multiplier": 1.20},
            {"transit_delay_days": 0, "quarantine_defect_pct": 0.25, "demand_surge_multiplier": 1.10},
        ]

        def _post(p: dict) -> tuple[int, dict]:
            resp = tc.post("/api/v1/simulate", json=p)
            return resp.status_code, resp.json()

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(_post, payloads))

        for status_code, body in results:
            assert status_code == 200, f"Concurrent /api/v1/simulate failed with {status_code}: {body}"
            assert "waterfall" in body and len(body["waterfall"]) == 5
