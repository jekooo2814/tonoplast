"""Stage 6 Reliability, Fault-Injection & Recovery Test Suite."""

from __future__ import annotations

import errno
from io import BytesIO
import os
from pathlib import Path
import subprocess
import sys
import time

from fastapi.testclient import TestClient
import pandas as pd
import pytest

from tonoplast.api.server import create_app
from tonoplast.desktop.workspaces import (
    create_workspace,
    get_active_workspace_slug,
    resolve_workspace_paths,
)
from tonoplast.engine import DatabaseWriteError, TonoplastClient
from tonoplast.ingestion import validate_and_prepare_table


def _seed_minimal_workspace(client: TonoplastClient) -> None:
    """Seed one clean PO + Item + Inventory + ASN line via validate_and_prepare_table."""
    client.bootstrap_schema_and_data()
    item_df = validate_and_prepare_table(
        pd.DataFrame(
            [
                {
                    "internal_part_num": "PART-REL-1",
                    "part_description": "Reliability Test Shaft",
                    "base_uom": "EA",
                }
            ]
        ),
        "ITEM_MASTER",
    ).dataframe
    po_df = validate_and_prepare_table(
        pd.DataFrame(
            [
                {
                    "po_number": "PO-REL-1",
                    "line_number": 1,
                    "supplier_id": "SUP-REL",
                    "internal_part_num": "PART-REL-1",
                    "ordered_qty": 100.0,
                    "ordered_uom": "EA",
                    "unit_price": 50.0,
                }
            ]
        ),
        "PURCHASE_ORDER_LINES",
    ).dataframe
    asn_df = validate_and_prepare_table(
        pd.DataFrame(
            [
                {
                    "asn_line_id": "ASN-REL-1",
                    "asn_number": "ASN-R-1",
                    "supplier_id": "SUP-REL",
                    "po_number_ref": "PO-REL-1",
                    "po_line_number_ref": 1,
                    "raw_supplier_sku": "PART-REL-1",
                    "raw_shipped_qty": 80.0,
                    "raw_shipped_uom": "EA",
                    "raw_eta_date": "2026-10-20",
                }
            ]
        ),
        "ASN_LINES_RAW",
    ).dataframe
    client.ingest_table("ITEM_MASTER", item_df)
    client.ingest_table("PURCHASE_ORDER_LINES", po_df)
    client.ingest_table("ASN_LINES_RAW", asn_df)


def test_s6_interrupted_import_and_disk_exhaustion_rollback_atomically(tmp_path, monkeypatch) -> None:
    """Interrupted import or ENOSPC during CSV write must leave DuckDB, memory, and disk CSV consistent."""
    ws = tmp_path / "ws_enospc"
    db = tmp_path / "db_enospc.duckdb"
    client = TonoplastClient(data_dir=ws, db_path=str(db), demo_mode=False)
    try:
        _seed_minimal_workspace(client)
        orig_csv = (ws / "asn_lines_raw.csv").read_bytes()
        assert client._fetch_df(f"SELECT COUNT(*) AS cnt FROM {client.sql_schema}.ASN_LINES_RAW").iloc[0]["cnt"] == 1

        new_asn = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "asn_line_id": "ASN-REL-NEW-1",
                        "asn_number": "ASN-NEW",
                        "supplier_id": "SUP-REL",
                        "po_number_ref": "PO-REL-1",
                        "po_line_number_ref": 1,
                        "raw_supplier_sku": "PART-REL-1",
                        "raw_shipped_qty": 100.0,
                        "raw_shipped_uom": "EA",
                        "raw_eta_date": "2026-10-21",
                    },
                    {
                        "asn_line_id": "ASN-REL-NEW-2",
                        "asn_number": "ASN-NEW",
                        "supplier_id": "SUP-REL",
                        "po_number_ref": "PO-REL-1",
                        "po_line_number_ref": 1,
                        "raw_supplier_sku": "PART-REL-1",
                        "raw_shipped_qty": 100.0,
                        "raw_shipped_uom": "EA",
                        "raw_eta_date": "2026-10-21",
                    },
                ]
            ),
            "ASN_LINES_RAW",
        ).dataframe

        def _fail_enospc(*args, **kwargs):
            raise OSError(errno.ENOSPC, "No space left on device")

        monkeypatch.setattr(pd.DataFrame, "to_csv", _fail_enospc)
        with pytest.raises(DatabaseWriteError):
            client.ingest_table("ASN_LINES_RAW", new_asn, persist_csv=True)

        # Must preserve prior 1-row state across memory, DuckDB, and untouched original CSV
        assert len(client.tables["ASN_LINES_RAW"]) == 1
        assert client.tables["ASN_LINES_RAW"].iloc[0]["asn_line_id"] == "ASN-REL-1"
        assert client._fetch_df(f"SELECT COUNT(*) AS cnt FROM {client.sql_schema}.ASN_LINES_RAW").iloc[0]["cnt"] == 1
        assert (ws / "asn_lines_raw.csv").read_bytes() == orig_csv
        assert list(ws.glob(".*.tmp")) == []
    finally:
        client.close()


def test_s6_interrupted_db_write_on_ingest_preserves_prior_state(tmp_path, monkeypatch) -> None:
    """Mid-transaction DuckDB error rolls back cleanly without altering CSV or memory."""
    ws = tmp_path / "ws_dberr"
    db = tmp_path / "db_dberr.duckdb"
    client = TonoplastClient(data_dir=ws, db_path=str(db), demo_mode=False)
    try:
        _seed_minimal_workspace(client)
        orig_csv = (ws / "asn_lines_raw.csv").read_bytes()

        bad_df = pd.DataFrame([{"asn_line_id": None, "asn_number": "A"}])  # violates NOT NULL in DuckDB
        with pytest.raises(DatabaseWriteError):
            client.ingest_table("ASN_LINES_RAW", bad_df, persist_csv=True)

        assert len(client.tables["ASN_LINES_RAW"]) == 1
        assert client._fetch_df(f"SELECT COUNT(*) AS cnt FROM {client.sql_schema}.ASN_LINES_RAW").iloc[0]["cnt"] == 1
        assert (ws / "asn_lines_raw.csv").read_bytes() == orig_csv
    finally:
        client.close()


def test_s6_failed_approval_rolls_back_db_csv_and_audit_atomically(tmp_path, monkeypatch) -> None:
    """If audit logging or disk fails during approve_harmonization_override, DB override must also roll back."""
    ws = tmp_path / "ws_apv"
    db = tmp_path / "db_apv.duckdb"
    client = TonoplastClient(data_dir=ws, db_path=str(db), demo_mode=False)
    try:
        _seed_minimal_workspace(client)

        def _boom_audit(*args, **kwargs):
            raise DatabaseWriteError("Simulated audit write crash")

        monkeypatch.setattr(client, "_log_audit_event", _boom_audit)
        with pytest.raises(DatabaseWriteError):
            client.approve_harmonization_override(
                asn_line_id="ASN-REL-1",
                resolved_part_num="PART-REL-1",
                normalized_qty=100.0,
                normalized_uom="EA",
                normalized_eta_date="2026-10-20",
            )

        assert len(client.tables["ASN_PLANNER_OVERRIDES"]) == 0
        db_cnt = client._fetch_df(f"SELECT COUNT(*) AS cnt FROM {client.sql_schema}.ASN_PLANNER_OVERRIDES").iloc[0]["cnt"]
        assert int(db_cnt) == 0
        assert not (ws / "asn_planner_overrides.csv").exists() or len(pd.read_csv(ws / "asn_planner_overrides.csv")) == 0
        _, valid = client.get_verified_audit_ledger()
        assert valid is True
    finally:
        client.close()


def test_s6_invalid_and_failed_rollback_keeps_db_csv_audit_consistent(tmp_path, monkeypatch) -> None:
    """Revert & Reset must preserve override and avoid false audit logs if DuckDB fails."""
    ws = tmp_path / "ws_rev"
    db = tmp_path / "db_rev.duckdb"
    client = TonoplastClient(data_dir=ws, db_path=str(db), demo_mode=False)
    try:
        _seed_minimal_workspace(client)
        client.approve_harmonization_override(
            asn_line_id="ASN-REL-1",
            resolved_part_num="PART-REL-1",
            normalized_qty=95.0,
            normalized_uom="EA",
            normalized_eta_date="2026-10-20",
        )
        # Invalid rollback for non-existent line -> idempotent no-op, 1 audit entry stays 1
        client.revert_planner_override("ASN-NON-EXISTENT")
        assert len(client.tables["AUDIT_LOG_LEDGER"]) == 1

        # Simulate DuckDB failure during DELETE FROM ASN_PLANNER_OVERRIDES
        assert client.conn is not None
        orig_execute = client.conn.execute

        class _ConnWrapper:
            def __getattr__(self, name):
                return getattr(client._orig_conn, name)

            def execute(self, sql, *args, **kwargs):
                if "DELETE FROM" in str(sql) and "ASN_PLANNER_OVERRIDES" in str(sql):
                    raise RuntimeError("Simulated DuckDB I/O error during rollback")
                return orig_execute(sql, *args, **kwargs)

        client._orig_conn = client.conn
        monkeypatch.setattr(client, "conn", _ConnWrapper())

        with pytest.raises(DatabaseWriteError):
            client.revert_planner_override("ASN-REL-1")

        # Restore real conn to inspect state
        monkeypatch.setattr(client, "conn", client._orig_conn)
        assert len(client.tables["ASN_PLANNER_OVERRIDES"]) == 1
        assert len(client.tables["AUDIT_LOG_LEDGER"]) == 1  # No phantom OVERRIDE_REVERTED!
        db_cnt = client._fetch_df(f"SELECT COUNT(*) AS cnt FROM {client.sql_schema}.ASN_PLANNER_OVERRIDES").iloc[0]["cnt"]
        assert int(db_cnt) == 1
        csv_ov = pd.read_csv(ws / "asn_planner_overrides.csv", dtype=str)
        assert len(csv_ov) == 1

        # Same atomicity check for reset_planner_overrides()
        monkeypatch.setattr(client, "conn", _ConnWrapper())
        with pytest.raises(DatabaseWriteError):
            client.reset_planner_overrides()
        monkeypatch.setattr(client, "conn", client._orig_conn)
        assert len(client.tables["ASN_PLANNER_OVERRIDES"]) == 1
        assert len(client.tables["AUDIT_LOG_LEDGER"]) == 1
    finally:
        client.close()


def test_s6_corrupted_duckdb_quarantined_and_recovered_from_csvs(tmp_path) -> None:
    """If .duckdb is corrupted on disk (e.g. power cut), engine quarantines it and rebuilds from CSVs."""
    ws = tmp_path / "ws_corrupt"
    db = tmp_path / "tonoplast_db.duckdb"
    client = TonoplastClient(data_dir=ws, db_path=str(db), demo_mode=False)
    try:
        _seed_minimal_workspace(client)
        client.approve_harmonization_override(
            asn_line_id="ASN-REL-1",
            resolved_part_num="PART-REL-1",
            normalized_qty=100.0,
            normalized_uom="EA",
            normalized_eta_date="2026-10-20",
        )
    finally:
        client.close()

    # Corrupt DuckDB file on disk while CSVs remain intact
    db.write_bytes(b"CORRUPTED_BINARY_HEADER_CRASH_MID_CHECKPOINT" * 25)

    restarted = TonoplastClient(data_dir=ws, db_path=str(db), demo_mode=False)
    try:
        mode, _ = restarted.bootstrap_schema_and_data()
        assert mode == "DUCKDB_EMBEDDED"
        # Forensic backup created
        backups = list(tmp_path.glob("tonoplast_db.duckdb.corrupt*"))
        assert len(backups) >= 1
        # Intact CSV data + SHA-256 ledger + overrides restored cleanly
        marts = restarted.compute_analytical_marts()
        row = marts["asn_lineage_mart"].iloc[0]
        assert float(row["harmonized_shipped_qty"]) == 100.0
        assert row["sku_match_method"] == "PLANNER_VERIFIED"
        ledger, valid = restarted.get_verified_audit_ledger()
        assert valid is True
        assert len(ledger) == 1
    finally:
        restarted.close()

    # Also verify corrupt attached same-stem DuckDB (tonoplast.duckdb) quarantines and recovers cleanly
    same_stem_db = tmp_path / "tonoplast.duckdb"
    same_stem_db.write_bytes(b"CORRUPT_ATTACHED_DB_BYTES" * 30)
    restarted_attached = TonoplastClient(data_dir=ws, db_path=str(same_stem_db), demo_mode=False)
    try:
        mode2, _ = restarted_attached.bootstrap_schema_and_data()
        assert mode2 == "DUCKDB_EMBEDDED"
        assert len(list(tmp_path.glob("tonoplast.duckdb.corrupt*"))) >= 1
        assert len(restarted_attached.compute_analytical_marts()["asn_lineage_mart"]) == 1
    finally:
        restarted_attached.close()


def test_s6_corrupted_upload_and_duplicate_api_requests_and_failed_export(tmp_path, monkeypatch) -> None:
    """Truncated upload, duplicate HTTP calls, and failed export preserve consistency and return structured errors."""
    app = create_app(data_dir=tmp_path / "api_ws", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app, raise_server_exceptions=False) as tc:
        csv_bytes = (
            b"asn_line_id,asn_number,supplier_id,po_number_ref,po_line_number_ref,raw_supplier_sku,raw_shipped_qty,raw_shipped_uom,raw_eta_date\n"
            b"ASN-DUP-1,ASN-D-1,SUP-1,PO-1,1,PART-1,50,EA,2026-10-20\n"
        )
        # First clean ingest
        r1 = tc.post("/api/v1/ingest/ASN_LINES_RAW", files={"file": ("asn.csv", csv_bytes, "text/csv")})
        assert r1.status_code == 200
        # Duplicate identical ingest -> idempotent row count
        r2 = tc.post("/api/v1/ingest/ASN_LINES_RAW", files={"file": ("asn.csv", csv_bytes, "text/csv")})
        assert r2.status_code == 200
        assert r2.json()["rows_loaded"] == 1

        # Interrupted / truncated XLSX archive -> clean 400/422, prior 1 row untouched
        r_bad = tc.post(
            "/api/v1/ingest/ASN_LINES_RAW",
            files={"file": ("broken.xlsx", b"PK\x03\x04TRUNCATED_ZIP_STREAM", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r_bad.status_code in (400, 422)
        assert tc.get("/api/v1/summary").json()["telemetry"]["table_row_counts"]["ASN_LINES_RAW"] == 1

        # Duplicate approve & duplicate revert -> valid chain & 200
        ov_payload = {
            "asn_line_id": "ASN-DUP-1",
            "resolved_part_num": "PART-1",
            "normalized_qty": 50.0,
            "normalized_uom": "EA",
            "normalized_eta_date": "2026-10-20",
        }
        assert tc.post("/api/v1/overrides", json=ov_payload).status_code == 200
        assert tc.post("/api/v1/overrides", json=ov_payload).status_code == 200
        assert tc.delete("/api/v1/overrides/ASN-DUP-1").status_code == 200
        assert tc.delete("/api/v1/overrides/ASN-DUP-1").status_code == 200
        audit_res = tc.get("/api/v1/audit").json()
        assert audit_res["chain_valid"] is True
        assert audit_res["count"] == 3  # 2 approvals + 1 actual revert (2nd revert was no-op)

        # Failed export -> structured HTTP 500 JSON, never crashes server or wipes workspace
        monkeypatch.setattr(app.state.client, "export_reconciliation_workbook", lambda: (_ for _ in ()).throw(OSError("Disk write error during export")))
        r_exp = tc.get("/api/v1/export/reconciliation")
        assert r_exp.status_code == 500
        assert "detail" in r_exp.json()
        assert tc.get("/api/v1/summary").status_code == 200


def test_s6_ledger_row0_deletion_prevents_event_id_collision_on_next_event(tmp_path) -> None:
    """Deleting row 1 of 2 in tampered audit CSV must NOT cause next event_id to collide and overwrite row 2."""
    ws = tmp_path / "ws_aud"
    client = TonoplastClient(data_dir=ws, db_path=":memory:", demo_mode=False)
    try:
        _seed_minimal_workspace(client)
        client.approve_harmonization_override("ASN-REL-1", "PART-REL-1", 90.0, "EA", "2026-10-20")
        client.approve_harmonization_override("ASN-REL-1", "PART-REL-1", 95.0, "EA", "2026-10-20")
        assert len(client.tables["AUDIT_LOG_LEDGER"]) == 2
        id2 = str(client.tables["AUDIT_LOG_LEDGER"].iloc[1]["event_id"])
    finally:
        client.close()

    # Tamper: delete row 0 (0001) on disk, leaving row 1 (0002)
    audit_path = ws / "audit_log_ledger.csv"
    df_aud = pd.read_csv(audit_path, dtype=str, keep_default_na=False)
    df_aud.iloc[1:].to_csv(audit_path, index=False)

    restarted = TonoplastClient(data_dir=ws, db_path=":memory:", demo_mode=False)
    try:
        restarted.bootstrap_schema_and_data()
        _, valid_before = restarted.get_verified_audit_ledger()
        assert valid_before is False

        restarted.approve_harmonization_override("ASN-REL-1", "PART-REL-1", 100.0, "EA", "2026-10-20")
        ledger_after, valid_after = restarted.get_verified_audit_ledger()
        assert valid_after is False
        assert len(ledger_after) == 2
        # New event_id must NOT equal surviving id2!
        assert str(ledger_after.iloc[1]["event_id"]) != id2
    finally:
        restarted.close()


def test_s6_real_subprocess_crash_restart_and_corrupt_workspace_metadata_recovery(tmp_path) -> None:
    """Real subprocess persistence + kill recovery + corrupt workspace.json / active_workspace.json resilience."""
    ws = tmp_path / "proc_ws"
    db = tmp_path / "proc_db.duckdb"
    env = dict(os.environ)
    env["TONOPLAST_DEMO_MODE"] = "false"

    # Subprocess 1: ingest + approve + flush cleanly
    script1 = f"""
import pandas as pd
from tonoplast.engine import TonoplastClient
from tonoplast.ingestion import validate_and_prepare_table
c = TonoplastClient(data_dir={str(ws)!r}, db_path={str(db)!r}, demo_mode=False)
c.bootstrap_schema_and_data()
asn = validate_and_prepare_table(pd.DataFrame([{{
    'asn_line_id': 'ASN-PROC-1', 'asn_number': 'ASN-P-1', 'supplier_id': 'SUP-1',
    'po_number_ref': 'PO-P-1', 'po_line_number_ref': 1, 'raw_supplier_sku': 'PART-P-1',
    'raw_shipped_qty': 42.0, 'raw_shipped_uom': 'EA', 'raw_eta_date': '2026-10-25'
}}]), 'ASN_LINES_RAW').dataframe
c.ingest_table('ASN_LINES_RAW', asn)
c.approve_harmonization_override('ASN-PROC-1', 'PART-P-1', 42.0, 'EA', '2026-10-25')
c.close()
"""
    res1 = subprocess.run([sys.executable, "-c", script1], capture_output=True, text=True, env=env, timeout=30)
    assert res1.returncode == 0, res1.stderr

    # Subprocess 2: open persistent DB, signal readiness, then hard-kill with proc.kill()
    script2 = f"""
import time
from tonoplast.engine import TonoplastClient
c = TonoplastClient(data_dir={str(ws)!r}, db_path={str(db)!r}, demo_mode=False)
c.bootstrap_schema_and_data()
print('READY', flush=True)
time.sleep(30)
"""
    proc = subprocess.Popen([sys.executable, "-c", script2], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    try:
        ready_line = proc.stdout.readline().strip() if proc.stdout else ""
        assert ready_line == "READY"
        proc.kill()
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()

    # Subprocess 3: restart fresh process on the same workspace after forced process termination
    script3 = f"""
import json
from tonoplast.engine import TonoplastClient
c = TonoplastClient(data_dir={str(ws)!r}, db_path={str(db)!r}, demo_mode=False)
mode, _ = c.bootstrap_schema_and_data()
marts = c.compute_analytical_marts()
ledger, valid = c.get_verified_audit_ledger()
print(json.dumps({{
    'mode': mode,
    'asn_rows': len(marts['asn_lineage_mart']),
    'qty': float(marts['asn_lineage_mart'].iloc[0]['harmonized_shipped_qty']),
    'chain_valid': valid,
    'audit_len': len(ledger),
}}))
c.close()
"""
    res3 = subprocess.run([sys.executable, "-c", script3], capture_output=True, text=True, env=env, timeout=30)
    assert res3.returncode == 0, res3.stderr
    import json

    out3 = json.loads(res3.stdout.strip().splitlines()[-1])
    assert out3 == {
        "mode": "DUCKDB_EMBEDDED",
        "asn_rows": 1,
        "qty": 42.0,
        "chain_valid": True,
        "audit_len": 1,
    }

    # Desktop workspace metadata corruption resilience
    home = tmp_path / "desktop_home"
    wsp = create_workspace("Plant Alpha", base_dir=home)
    (home / "active_workspace.json").write_text("{corrupt json!!!", encoding="utf-8")
    wsp.meta_path.write_text("{corrupt workspace json", encoding="utf-8")
    assert get_active_workspace_slug(home) == "default"
    recovered_ws = resolve_workspace_paths("Plant Alpha", base_dir=home)
    assert recovered_ws.display_name == "Plant Alpha"
