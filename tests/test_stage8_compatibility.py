"""Stage 8 Compatibility, Packaging, Encoding, Locale & Missing-Dependency Tests."""

from __future__ import annotations

import builtins
import json
import os
from pathlib import Path
import subprocess
import sys

from fastapi.testclient import TestClient
import pandas as pd
import pytest

from tonoplast.api.server import create_app
from tonoplast.desktop import launcher as desktop_launcher
from tonoplast.engine import TonoplastClient
from tonoplast.engine.domain_config import WorkspaceConfig
from tonoplast.ingestion import load_tabular_file, validate_and_prepare_table


def test_s8_csv_encodings_utf8_bom_utf16_le_be_and_latin1(tmp_path) -> None:
    """Verify CSV/TSV exports load cleanly across UTF-8, UTF-8-SIG, UTF-16 LE/BE BOM, and Latin-1."""
    rows = "po_number_ref\traw_supplier_sku\traw_shipped_qty\traw_shipped_uom\tcarrier_name\n00451\tSKU-10\t12\tEA\tMüller Logistik\n"
    for enc in ("utf-8", "utf-8-sig", "utf-16", "utf-16-be", "latin-1"):
        raw = rows.encode(enc)
        f = tmp_path / f"asn_{enc.replace('-', '_')}.csv"
        f.write_bytes(raw)
        df_bytes = load_tabular_file(raw, filename=f.name)
        df_path = load_tabular_file(f)
        for df in (df_bytes, df_path):
            assert list(df.columns) == ["po_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "carrier_name"]
            rep = validate_and_prepare_table(df, "ASN_LINES_RAW")
            assert rep.is_valid
            assert str(rep.dataframe.iloc[0]["po_number_ref"]) == "00451"
            assert "Müller" in str(rep.dataframe.iloc[0]["carrier_name"])


def test_s8_missing_optional_pdfplumber_fails_cleanly_while_core_works(tmp_path, monkeypatch) -> None:
    """Missing optional pdfplumber extra produces clear guidance without breaking CSV/XLSX/API workflows."""
    real_import = builtins.__import__

    def _no_pdfplumber(name, *args, **kwargs):
        if name == "pdfplumber" or name.startswith("pdfplumber."):
            raise ImportError("No module named 'pdfplumber'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _no_pdfplumber)
    with pytest.raises(ValueError, match="tonoplast\\[pdf\\]"):
        load_tabular_file(b"%PDF-1.4\n", filename="dispatch.pdf")

    # Core CSV workflow remains unaffected
    csv_raw = b"po_number_ref,raw_supplier_sku,raw_shipped_qty,raw_shipped_uom\nPO-1,SKU-1,5,EA\n"
    df = load_tabular_file(csv_raw, filename="dispatch.csv")
    assert len(df) == 1


def test_s8_missing_optional_pywebview_falls_back_to_browser(tmp_path, monkeypatch) -> None:
    """Missing optional pywebview falls back cleanly to system browser without crashing desktop launcher."""
    real_import = builtins.__import__

    def _no_webview(name, *args, **kwargs):
        if name == "webview":
            raise ImportError("No module named 'webview'")
        return real_import(name, *args, **kwargs)

    class _FakeProc:
        def __init__(self):
            self.returncode = 0
            self._polls = 0

        def poll(self):
            self._polls += 1
            return 0 if self._polls >= 2 else None

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0

    opened_urls: list[str] = []
    monkeypatch.setenv("TONOPLAST_HOME", str(tmp_path))
    monkeypatch.setattr(builtins, "__import__", _no_webview)
    monkeypatch.setattr(desktop_launcher, "get_desktop_home", lambda: tmp_path)
    monkeypatch.setattr(desktop_launcher.subprocess, "Popen", lambda *a, **kw: _FakeProc())
    monkeypatch.setattr(desktop_launcher, "wait_for_http_ready", lambda *a, **kw: True)
    monkeypatch.setattr(desktop_launcher.webbrowser, "open", lambda u: opened_urls.append(u) or True)

    rc = desktop_launcher.launch_desktop(workspace="s8_fallback", demo_mode=False, browser_only=False)
    assert rc == 0
    assert len(opened_urls) == 1 and opened_urls[0].startswith("http://127.0.0.1:")


def test_s8_locale_currency_timezone_and_ascii_cli_execution(tmp_path, monkeypatch) -> None:
    """Verify multi-currency/locale configs and Windows ASCII console encoding on CLI commands."""
    monkeypatch.setenv("TONOPLAST_CURRENCY_CODE", "EUR")
    monkeypatch.delenv("TONOPLAST_CURRENCY_SYMBOL", raising=False)
    monkeypatch.setenv("TONOPLAST_TIMEZONE", "Europe/Berlin")
    monkeypatch.setenv("TONOPLAST_NUMBER_FORMAT", "eu")
    ws = WorkspaceConfig.from_env()
    assert ws.currency_code == "EUR"
    assert ws.currency_symbol == "€"
    assert ws.timezone == "Europe/Berlin"
    assert ws.number_format == "eu"

    # Execute CLI subprocess under strict ASCII stdio encoding + EUR currency
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "ascii"
    env["TONOPLAST_CURRENCY_CODE"] = "EUR"
    out_xlsx = tmp_path / "pack.xlsx"
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "tonoplast.cli",
            "audit",
            "--demo",
            "--input-dir",
            str(tmp_path / "demo"),
            "--out",
            str(out_xlsx),
            "--json",
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    assert res.returncode == 0, res.stderr
    assert out_xlsx.exists()
    payload = json.loads(res.stdout)
    assert "net_exposure" in payload


def test_s8_low_memory_duckdb_limit_and_bundled_package_resources(tmp_path, monkeypatch) -> None:
    """Verify engine works under constrained DuckDB 128MB limit when TONOPLAST_DUCKDB_THREADS=1 and bundles all runtime assets."""
    monkeypatch.setenv("TONOPLAST_DUCKDB_THREADS", "1")
    monkeypatch.setenv("TONOPLAST_DUCKDB_MEMORY_LIMIT", "128MB")
    client = TonoplastClient(data_dir=str(tmp_path / "lowmem"), db_path=":memory:", demo_mode=True)
    try:
        client.bootstrap_schema_and_data()
        assert client.conn is not None
        client.conn.execute("SET preserve_insertion_order = false")
        marts = client.compute_analytical_marts()
        assert len(marts["triage_queue"]) > 0
        assert len(client.export_reconciliation_workbook()) > 4000
    finally:
        client.close()

    # Check packaged assets exist inside src/tonoplast
    pkg_root = Path(__file__).resolve().parents[1] / "src" / "tonoplast"
    assert (pkg_root / "engine" / "schema.sql").is_file()
    assert (pkg_root / "engine" / "views.sql").is_file()
    assert (pkg_root / "web_dist" / "index.html").is_file()
    assert any((pkg_root / "rules").glob("*.yml"))
