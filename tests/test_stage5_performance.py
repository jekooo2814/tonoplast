"""Stage 5 Performance & Scalability Regression Guards (BUG-019 through BUG-022)."""

from __future__ import annotations

from datetime import datetime
import math
import time

import pandas as pd
import pytest

from tonoplast.data_generator.chaos_injector import generate_inbound_asn_chaos
from tonoplast.data_generator.erp_master_gen import build_all_erp_tables
import tonoplast.engine.client as client_mod
from tonoplast.engine.client import TonoplastClient
import tonoplast.engine.harmonizer as harmonizer_mod
from tonoplast.ingestion.loader import validate_and_prepare_table


def test_s5_no_per_row_ngram_index_rebuild(tmp_path, monkeypatch) -> None:
    """BUG-019: Catalog n-gram inverted index is built on catalog refresh, never per ASN row."""
    calls = 0
    orig_build = harmonizer_mod.build_ngram_inverted_index

    def _counting_build(catalog):
        nonlocal calls
        calls += 1
        return orig_build(catalog)

    monkeypatch.setattr(harmonizer_mod, "build_ngram_inverted_index", _counting_build)
    monkeypatch.setattr(client_mod, "build_ngram_inverted_index", _counting_build)

    tables = build_all_erp_tables(seed=20261220)
    base_asn = generate_inbound_asn_chaos(tables, extra_batch_rows=180, seed=20261220)
    expanded = pd.concat([base_asn] * 3, ignore_index=True)
    expanded["asn_line_id"] = [f"ASN-IDX-{i:04d}" for i in range(1, len(expanded) + 1)]

    client = TonoplastClient(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=False)
    try:
        client.tables = {k: v.copy() for k, v in tables.items()}
        client.tables["ASN_LINES_RAW"] = expanded
        client.bootstrap_schema_and_data()
        calls_after_bootstrap = calls
        client.compute_analytical_marts()
        calls_during_marts = calls - calls_after_bootstrap

        assert calls_after_bootstrap == 1
        assert calls_during_marts == 0
    finally:
        client.close()


def test_s5_udf_sku_cache_invalidation_on_catalog_refresh(tmp_path) -> None:
    """BUG-022: Bounded UDF SKU cache invalidates immediately when SUPPLIER_CATALOG_CROSS_REF updates."""
    client = TonoplastClient(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=False)
    try:
        client.bootstrap_schema_and_data()
        item_df = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "internal_part_num": "ENG-SHAFT-900",
                        "part_description": "Drive Shaft 900",
                        "base_uom": "EA",
                    }
                ]
            ),
            "ITEM_MASTER",
        ).dataframe
        client.ingest_table("ITEM_MASTER", item_df, persist_csv=False)

        sup_df = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "supplier_id": "SUP-S5",
                        "supplier_name": "Stage 5 Supplier",
                        "default_date_format": "YYYY-MM-DD",
                    }
                ]
            ),
            "SUPPLIER_MASTER",
        ).dataframe
        client.ingest_table("SUPPLIER_MASTER", sup_df, persist_csv=False)

        asn_df = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "asn_line_id": "ASN-CACHE-1",
                        "asn_number": "ASN-C-1",
                        "supplier_id": "SUP-S5",
                        "po_number_ref": "PO-MISSING-900",
                        "po_line_number_ref": 1,
                        "raw_supplier_sku": "SUP-UNKNOWN-ALIAS-99",
                        "raw_shipped_qty": 10.0,
                        "raw_shipped_uom": "EA",
                        "raw_eta_date": "2026-10-12",
                        "ingested_at": datetime(2026, 10, 10, 9, 0, 0),
                    }
                ]
            ),
            "ASN_LINES_RAW",
        ).dataframe
        client.ingest_table("ASN_LINES_RAW", asn_df, persist_csv=False)

        # First run populates UDF memo cache with UNRESOLVED
        first_marts = client.compute_analytical_marts()
        first_row = first_marts["asn_lineage_mart"].iloc[0]
        assert first_row["sku_match_method"] == "UNRESOLVED"

        # Now add a catalog cross-reference matching that SKU directly
        xref_df = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "xref_id": "XR-S5-1",
                        "supplier_id": "SUP-S5",
                        "supplier_part_num": "SUP-UNKNOWN-ALIAS-99",
                        "internal_part_num": "ENG-SHAFT-900",
                        "is_active": True,
                    }
                ]
            ),
            "SUPPLIER_CATALOG_CROSS_REF",
        ).dataframe
        client.ingest_table("SUPPLIER_CATALOG_CROSS_REF", xref_df, persist_csv=False)

        second_marts = client.compute_analytical_marts()
        second_row = second_marts["asn_lineage_mart"].iloc[0]
        assert second_row["resolved_part_num"] == "ENG-SHAFT-900"
        assert second_row["sku_match_method"] == "VENDOR_CATALOG_ALIAS"
    finally:
        client.close()


def test_s5_exposure_summary_matches_sql_view_and_policy_ratio(tmp_path) -> None:
    """BUG-021: Baseline ROI summary matches vw_exposure_summary and respects POLICY_PARAMETERS."""
    client = TonoplastClient(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=True)
    try:
        client.bootstrap_schema_and_data()
        assert client.conn is not None
        client.conn.execute(
            f"UPDATE {client.sql_schema}.POLICY_PARAMETERS SET policy_value = 0.25 WHERE policy_key = 'EBITDA_MARGIN_RATIO'"
        )
        client._baseline_cache = None

        marts = client.compute_analytical_marts()
        roi_python = marts["financial_roi_mart"]
        roi_sql = client._fetch_df(f"SELECT * FROM {client.sql_schema}.vw_exposure_summary").iloc[0].to_dict()

        mapping = {
            "unreconciled_exposure": "unreconciled_exposure",
            "net_exposure": "net_exposure",
            "cleared_false_alarms_value": "false_alarm_value_cleared",
            "plant_idle_cost": "plant_idle_cost",
            "contribution_margin_at_risk": "contribution_margin_at_risk",
            "unrecoverable_stoppage_exposure": "unrecoverable_stoppage_exposure",
            "total_stoppage_exposure": "total_stoppage_exposure",
            "estimated_expedite_cost": "estimated_expedite_cost",
        }
        for py_col, sql_col in mapping.items():
            assert float(roi_python[py_col]) == pytest.approx(float(roi_sql[sql_col]), abs=0.02)
    finally:
        client.close()


def test_s5_10k_validate_and_reconcile_performance_guard(tmp_path) -> None:
    """BUG-020: 10,000-row tabular validation completes fast without O(N) pandas timestamp traps."""
    tables = build_all_erp_tables(seed=20261220)
    base_asn = generate_inbound_asn_chaos(tables, extra_batch_rows=180, seed=20261220)
    reps = math.ceil(10000 / len(base_asn))
    asn_10k = pd.concat([base_asn] * reps, ignore_index=True).iloc[:10000].copy()
    asn_10k["asn_line_id"] = [f"ASN-10K-{i:05d}" for i in range(1, 10001)]
    asn_10k.loc[20:, "legacy_etl_status"] = "HISTORICAL_ARCHIVE"
    asn_10k["ingested_at"] = "2026-10-15T08:30:00"

    t0 = time.perf_counter()
    report = validate_and_prepare_table(asn_10k, "ASN_LINES_RAW")
    validate_sec = time.perf_counter() - t0

    assert len(report.dataframe) == 10000
    assert report.missing_required == []
    assert validate_sec < 5.0


def test_s5_views_uom_and_date_fast_path_parity(tmp_path) -> None:
    """BUG-021: DuckDB SQL fast-paths in vw_asn_harmonized_lineage match UDFs on edge inputs."""
    client = TonoplastClient(data_dir=tmp_path / "ws", db_path=":memory:", demo_mode=False)
    try:
        client.bootstrap_schema_and_data()
        item_df = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "internal_part_num": "PART-FP-1",
                        "part_description": "Fast Path Part",
                        "base_uom": "EA",
                    }
                ]
            ),
            "ITEM_MASTER",
        ).dataframe
        client.ingest_table("ITEM_MASTER", item_df, persist_csv=False)

        asn_df = validate_and_prepare_table(
            pd.DataFrame(
                [
                    {
                        "asn_line_id": "ASN-FP-OK",
                        "asn_number": "ASN-1",
                        "supplier_id": "SUP-1",
                        "po_number_ref": "PO-1",
                        "po_line_number_ref": 1,
                        "raw_supplier_sku": "PART-FP-1",
                        "raw_shipped_qty": 12.345,
                        "raw_shipped_uom": "EA",
                        "raw_eta_date": "2026-10-15",
                        "ingested_at": datetime(2026, 10, 10, 8, 0, 0),
                    },
                    {
                        "asn_line_id": "ASN-FP-BAD",
                        "asn_number": "ASN-2",
                        "supplier_id": "SUP-1",
                        "po_number_ref": "PO-1",
                        "po_line_number_ref": 1,
                        "raw_supplier_sku": "PART-FP-1",
                        "raw_shipped_qty": -5.0,
                        "raw_shipped_uom": "EA",
                        "raw_eta_date": "2026-02-30",
                        "ingested_at": datetime(2026, 10, 10, 8, 0, 0),
                    },
                ]
            ),
            "ASN_LINES_RAW",
        ).dataframe
        client.ingest_table("ASN_LINES_RAW", asn_df, persist_csv=False)

        marts = client.compute_analytical_marts()
        by_id = marts["asn_lineage_mart"].set_index("asn_line_id")
        assert float(by_id.loc["ASN-FP-OK", "harmonized_shipped_qty"]) == pytest.approx(12.35, abs=0.01)
        assert str(by_id.loc["ASN-FP-OK", "harmonized_eta_date"])[:10] == "2026-10-15"
        assert float(by_id.loc["ASN-FP-BAD", "harmonized_shipped_qty"]) == pytest.approx(0.0, abs=0.01)
        assert pd.isna(by_id.loc["ASN-FP-BAD", "harmonized_eta_date"])
    finally:
        client.close()
