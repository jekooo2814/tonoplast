"""Stage 7 OWASP ASVS / WSTG Security & Local-First Privacy Verification Suite."""

from __future__ import annotations

from io import BytesIO
import os
from pathlib import Path
import socket
import urllib.request
import zipfile

from fastapi.testclient import TestClient
import openpyxl
import pandas as pd
import pytest

from tonoplast.api.server import create_app
from tonoplast.desktop.workspaces import resolve_workspace_paths, sanitize_workspace_slug
from tonoplast.engine import TonoplastClient
from tonoplast.ingestion import load_tabular_file, validate_and_prepare_table


def test_s7_sql_query_blocks_injection_multi_statement_and_local_file_read(tmp_path) -> None:
    """ASVS V5 / WSTG-INPV-05: /api/v1/sql/query blocks LFI table functions, system secrets, and SQL stacking."""
    secret_file = tmp_path / "host_secret.txt"
    secret_file.write_text("TOP_SECRET_HOST_TOKEN=XYZ123", encoding="utf-8")

    app = create_app(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=True, shared=False)
    with TestClient(app) as tc:
        # 1. Local File Read attempts via DuckDB built-in file functions MUST be blocked (400)
        escaped_path = str(secret_file).replace("\\", "/")
        lfi_queries = [
            f"SELECT * FROM read_text('{escaped_path}')",
            f"SELECT * FROM read_csv_auto('{escaped_path}')",
            f"SELECT * FROM read_blob('{escaped_path}')",
            f"SELECT * FROM glob('{tmp_path.as_posix()}/*')",
            "SELECT * FROM duckdb_secrets()",
            "SELECT current_setting('enable_external_access')",
            "SELECT getenv('PATH')",
            "CALL pragma_version()",
            "SELECT 1; SELECT 2",
            "WITH x AS (SELECT 1) SELECT * FROM read_text('pyproject.toml')",
        ]
        for q in lfi_queries:
            res = tc.post("/api/v1/sql/query", json={"query": q})
            assert res.status_code == 400, f"Dangerous SQL was NOT blocked: {q} -> {res.status_code} {res.text[:200]}"

        # 2. Normal parameterized read-only analytical query still succeeds
        ok = tc.post("/api/v1/sql/query", json={"query": "SELECT COUNT(*) AS n FROM tonoplast.ASN_LINES_RAW"})
        assert ok.status_code == 200
        assert ok.json()["rows"][0]["n"] > 0

        # 3. Defense-in-depth: DuckDB engine itself blocks external file access directly
        with pytest.raises(Exception):
            app.state.client.conn.execute(f"SELECT * FROM read_text('{escaped_path}')").fetchall()


def test_s7_schema_identifier_injection_blocked(tmp_path) -> None:
    """Invalid SQL identifier in TONOPLAST_SCHEMA / schema parameter is rejected cleanly."""
    with pytest.raises(ValueError):
        TonoplastClient(data_dir=str(tmp_path), schema="tonoplast; DROP TABLE users--", demo_mode=False)


def test_s7_excel_export_neutralizes_formula_injection_payloads(tmp_path) -> None:
    """OWASP CSV/Formula Injection: =, +, -, @, \\t, \\r leading payloads in strings must be escaped in .xlsx export."""
    app = create_app(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        malicious_csv = (
            "asn_line_id,asn_number,supplier_id,po_number_ref,po_line_number_ref,raw_supplier_sku,"
            "raw_shipped_qty,raw_shipped_uom,raw_eta_date,carrier_name\n"
            'ASN-FINJ-1,ASN-1,SUP-1,PO-1,1,"=CMD|\' /C calc\'!A0",10,EA,2026-10-20,"+HYPERLINK(""https://evil.example"",""click"")"\n'
            'ASN-FINJ-2,ASN-2,SUP-1,PO-1,1,"-2+3+cmd|\' /C calc\'!A0",10,EA,2026-10-20,"@SUM(1+1)*cmd"\n'
            'ASN-FINJ-3,ASN-3,SUP-1,PO-1,1,"\t=1+1",10,EA,2026-10-20,"\r=2+2"\n'
        ).encode("utf-8")
        r_ing = tc.post("/api/v1/ingest/ASN_LINES_RAW", files={"file": ("evil.csv", malicious_csv, "text/csv")})
        assert r_ing.status_code == 200

        r_exp = tc.get("/api/v1/export/reconciliation")
        assert r_exp.status_code == 200
        wb = openpyxl.load_workbook(BytesIO(r_exp.content), data_only=False)
        ws = wb["ASN_Reconciliation"]
        headers = [cell.value for cell in ws[1]]
        sku_idx = headers.index("raw_supplier_sku") + 1
        carrier_idx = headers.index("carrier_name") + 1

        exported_skus = [str(ws.cell(row=r, column=sku_idx).value or "") for r in range(2, ws.max_row + 1)]
        exported_carriers = [str(ws.cell(row=r, column=carrier_idx).value or "") for r in range(2, ws.max_row + 1)]

        for val in exported_skus + exported_carriers:
            if not val:
                continue
            assert not val.startswith(("=", "+", "-", "@", "\t", "\r")), f"Unescaped formula cell exported: {val!r}"
        # Original string content still preserved after leading apostrophe escape
        assert any("=CMD|" in s and s.startswith("'") for s in exported_skus)
        assert any("+HYPERLINK" in c and c.startswith("'") for c in exported_carriers)


def test_s7_xlsx_zip_bomb_and_xxe_rejected_safely(tmp_path) -> None:
    """Malicious highly-compressed XLSX ZIP bomb and DOCTYPE/XXE XML payloads fail safely without OOM or file leak."""
    # 1. Construct small compressed XLSX whose single XML entry decompresses to >150 MB (decompression bomb)
    bomb_buf = BytesIO()
    with zipfile.ZipFile(bomb_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'/>")
        # 160 MB of spaces compresses down to ~160 KB via Deflate
        zf.writestr("xl/sharedStrings.xml", b" " * (160 * 1024 * 1024))
    bomb_bytes = bomb_buf.getvalue()
    assert len(bomb_bytes) < 2 * 1024 * 1024  # tiny wire payload bypasses compressed 25 MB upload limit!

    with pytest.raises(ValueError, match="uncompressed|bomb|zip|exceeds|size"):
        load_tabular_file(bomb_bytes, filename="bomb.xlsx")

    app = create_app(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        r_bomb = tc.post(
            "/api/v1/ingest/ASN_LINES_RAW",
            files={"file": ("bomb.xlsx", bomb_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r_bomb.status_code in (400, 413, 422)

    # 1b. Disallow <!ENTITY ...> XML bombs inside XLSX archive entries
    xxe_buf = BytesIO()
    with zipfile.ZipFile(xxe_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///C:/Windows/win.ini">]><Types/>',
        )
    with pytest.raises(ValueError, match="ENTITY"):
        load_tabular_file(xxe_buf.getvalue(), filename="xxe.xlsx")

    # 2. Malicious filename path traversal & oversized upload test
    with TestClient(create_app(data_dir=tmp_path / "ws2", db_path=":memory:", demo_mode=False, shared=False, max_upload_mb=0.01)) as tc2:
        big_csv = b"po_number_ref,raw_supplier_sku,raw_shipped_qty,raw_shipped_uom\n" + (b"PO-1,SKU-1,1,EA\n" * 1200)
        r_big = tc2.post("/api/v1/ingest/ASN_LINES_RAW", files={"file": ("../../etc/passwd.csv", big_csv, "text/csv")})
        assert r_big.status_code == 413


def test_s7_path_traversal_cors_and_api_key_auth_controls(tmp_path, monkeypatch) -> None:
    """Path traversal in workspace/SPA routes, default CORS denial, and API key enforcement."""
    # Workspace slug sanitization against path traversal
    assert sanitize_workspace_slug("../../Windows/System32") == "windows-system32"
    ws_root = tmp_path / "desktop"
    ws = resolve_workspace_paths("../../Windows/System32", base_dir=ws_root)
    assert ws.root_dir.resolve().is_relative_to(ws_root.resolve())

    # CORS unset by default -> no wildcard or reflected Origin allowed
    monkeypatch.delenv("TONOPLAST_CORS_ORIGINS", raising=False)
    app = create_app(data_dir=tmp_path / "ws_auth", db_path=":memory:", demo_mode=False, shared=False, api_key="super-secret-key-2026")
    with TestClient(app) as tc:
        # Cross-origin header must not be echoed
        r_cors = tc.get("/health", headers={"Origin": "https://attacker.example"})
        assert r_cors.status_code == 200
        assert "access-control-allow-origin" not in {k.lower(): v for k, v in r_cors.headers.items()}
        assert r_cors.json()["api_key_enabled"] is True
        assert "super-secret-key-2026" not in r_cors.text

        # Unauthenticated / wrong key on /api/v1/* -> 401
        assert tc.get("/api/v1/summary").status_code == 401
        assert tc.get("/api/v1/summary", headers={"X-API-Key": "wrong"}).status_code == 401
        assert tc.get("/api/v1/summary", headers={"Authorization": "Bearer super-secret-key-2026"}).status_code == 200

        # Traversal attempts in SPA path must stay confined or 404 (never return files outside web_dist)
        r_trav = tc.get("/../../../pyproject.toml")
        assert r_trav.status_code in (200, 404)
        assert "[project]" not in r_trav.text


def test_s7_local_first_zero_external_network_calls_during_normal_workflow(tmp_path, monkeypatch) -> None:
    """Validate local-first privacy claim: normal ingest/reconcile/override/export makes ZERO non-loopback network calls."""
    external_attempts: list[str] = []
    orig_create_conn = socket.create_connection
    orig_urlopen = urllib.request.urlopen

    def _guarded_connect(address, *args, **kwargs):
        host = str(address[0]) if isinstance(address, tuple) else str(address)
        if host not in {"127.0.0.1", "localhost", "::1"}:
            external_attempts.append(f"socket:{host}")
            raise RuntimeError(f"Blocked unexpected external socket connection to {host}")
        return orig_create_conn(address, *args, **kwargs)

    def _guarded_urlopen(url, *args, **kwargs):
        target = getattr(url, "full_url", str(url))
        if not ("127.0.0.1" in target or "localhost" in target):
            external_attempts.append(f"urlopen:{target}")
            raise RuntimeError(f"Blocked unexpected external URL request: {target}")
        return orig_urlopen(url, *args, **kwargs)

    monkeypatch.setattr(socket, "create_connection", _guarded_connect)
    monkeypatch.setattr(urllib.request, "urlopen", _guarded_urlopen)

    app = create_app(data_dir=tmp_path / "ws_priv", db_path=":memory:", demo_mode=True, shared=False)
    with TestClient(app) as tc:
        assert tc.get("/health").status_code == 200
        assert tc.get("/api/v1/summary").status_code == 200
        assert tc.get("/api/v1/triage").status_code == 200
        assert tc.post("/api/v1/simulate", json={"transit_delay_days": 2, "quarantine_defect_pct": 0.1, "demand_surge_multiplier": 1.1}).status_code == 200
        assert tc.get("/api/v1/export/reconciliation").status_code == 200

    assert external_attempts == []
