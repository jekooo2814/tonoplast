"""Stage 1 ISTQB Functional Test Suite covering all 10 core Tonoplast modules."""

from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from pathlib import Path
import threading

from fastapi.testclient import TestClient
import openpyxl
import pandas as pd
import pytest

from tonoplast.api.server import create_app
from tonoplast.engine import DatabaseBootstrapError, DatabaseWriteError, TonoplastClient
from tonoplast.engine.harmonizer import normalize_uom_quantity, parse_asn_date, resolve_supplier_sku
from tonoplast.ingestion import (
    auto_map_columns,
    load_tabular_file,
    parse_mapping_profile,
    validate_and_prepare_table,
)


# ---------------------------------------------------------------------------
# 1. Ingestion (CSV, XLSX, XLSM, PDF, Multi-sheet, Empty, Malformed, Types)
# ---------------------------------------------------------------------------

def test_s1_ingestion_xlsm_empty_and_malformed_inputs(tmp_path) -> None:
    # XLSM workbook loading
    buf = BytesIO()
    pd.DataFrame([{"internal_part_num": "P-1", "part_description": "Gear", "base_uom": "EA"}]).to_excel(
        buf, index=False, engine="openpyxl"
    )
    xlsm_df = load_tabular_file(buf.getvalue(), filename="items.xlsm")
    rep_xlsm = validate_and_prepare_table(xlsm_df, "ITEM_MASTER")
    assert rep_xlsm.is_valid is True
    assert rep_xlsm.rows_loaded == 1

    # Headers-only CSV -> 0 rows, not valid
    headers_only = b"internal_part_num,part_description,base_uom\n"
    df_hdr = load_tabular_file(headers_only, filename="empty_rows.csv")
    rep_hdr = validate_and_prepare_table(df_hdr, "ITEM_MASTER")
    assert rep_hdr.rows_loaded == 0
    assert rep_hdr.is_valid is False
    assert any("0 non-empty data rows" in w for w in rep_hdr.warnings)

    # Completely empty CSV bytes -> raises pandas EmptyDataError or ValueError
    with pytest.raises(Exception):
        load_tabular_file(b"", filename="empty.csv")

    # Corrupted XLSX bytes
    with pytest.raises(Exception):
        load_tabular_file(b"not-a-valid-xlsx-zip", filename="corrupt.xlsx")

    # Latin-1 encoded CSV with non-UTF-8 characters
    latin1_csv = "internal_part_num,part_description,base_uom\nP-LAT-1,Schr\xe4grolle 20mm,EA\n".encode("latin-1")
    df_lat = load_tabular_file(latin1_csv, filename="latin1.csv")
    rep_lat = validate_and_prepare_table(df_lat, "ITEM_MASTER")
    assert rep_lat.is_valid is True
    assert "Schrägrolle" in rep_lat.dataframe.iloc[0]["part_description"]


def test_s1_ingestion_duplicate_headers_and_invalid_numeric_types() -> None:
    # Duplicate columns inside a DataFrame
    dup_df = pd.DataFrame(
        [["P-1", "Desc 1", "EA", "P-2"]],
        columns=["internal_part_num", "part_description", "base_uom", "internal_part_num"],
    )
    rep = validate_and_prepare_table(dup_df, "ITEM_MASTER")
    assert rep.is_valid is True
    assert rep.dataframe.columns.is_unique
    assert rep.dataframe.iloc[0]["internal_part_num"] == "P-1"

    # Malformed numeric quantities coerce safely without crashing
    bad_num_df = pd.DataFrame(
        [{"po_number_ref": "PO-1", "raw_supplier_sku": "SKU-1", "raw_shipped_qty": "N/A", "raw_shipped_uom": "EA"}]
    )
    rep_asn = validate_and_prepare_table(bad_num_df, "ASN_LINES_RAW")
    assert rep_asn.is_valid is True
    assert float(rep_asn.dataframe.iloc[0]["raw_shipped_qty"]) == 0.0


def test_s1_api_ingest_multisheet_workbook_picks_matching_sheet_without_explicit_sheet(tmp_path) -> None:
    """Preview skips 00_UPLOAD_GUIDE via _pick_default_sheet; commit /ingest/{table} should match."""
    wb_buf = BytesIO()
    with pd.ExcelWriter(wb_buf, engine="openpyxl") as writer:
        pd.DataFrame([{"upload_order": 1, "target_table": "ITEM_MASTER"}]).to_excel(
            writer, sheet_name="00_UPLOAD_GUIDE", index=False
        )
        pd.DataFrame([{"internal_part_num": "SKU-X1", "part_description": "Bolt", "base_uom": "EA"}]).to_excel(
            writer, sheet_name="ITEM_MASTER", index=False
        )

    app = create_app(data_dir=str(tmp_path), db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as client:
        prev = client.post(
            "/api/v1/ingest/ITEM_MASTER/preview",
            files={"file": ("starter.xlsx", wb_buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert prev.status_code == 200
        assert prev.json()["selected_sheet"] == "ITEM_MASTER"

        commit = client.post(
            "/api/v1/ingest/ITEM_MASTER",
            files={"file": ("starter.xlsx", wb_buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert commit.status_code == 200, commit.text
        assert commit.json()["rows_loaded"] == 1


# ---------------------------------------------------------------------------
# 2. Column Mapping (Aliases, Unknown, Ambiguous, Conflicting, Profile Keys)
# ---------------------------------------------------------------------------

def test_s1_column_mapping_conflicts_and_profile_target_table_validation() -> None:
    df = pd.DataFrame([{"ColA": "PO-1", "ColB": "SKU-1", "ColC": 10}])

    # Conflicting explicit_mapping: two source cols mapped to same target
    mapped_df, rename_map = auto_map_columns(
        df,
        "PURCHASE_ORDER_LINES",
        explicit_mapping={"ColA": "po_number", "ColB": "po_number", "ColC": "ordered_qty"},
    )
    assert rename_map["ColA"] == "po_number"
    assert "ColB" not in rename_map
    assert mapped_df.columns.is_unique

    # Unknown target column raises ValueError
    with pytest.raises(ValueError, match="Unknown target column"):
        auto_map_columns(df, "PURCHASE_ORDER_LINES", explicit_mapping={"ColA": "nonexistent_col"})

    # Profile JSON using "target_table" (as emitted by ImportMapperTab) must enforce table check
    ui_style_profile = '{"version": 1, "target_table": "PURCHASE_ORDER_LINES", "explicit_mapping": {"ColA": "po_number_ref"}}'
    with pytest.raises(ValueError, match="does not match"):
        parse_mapping_profile(ui_style_profile, target_table="ASN_LINES_RAW")


# ---------------------------------------------------------------------------
# 3. SKU Harmonization (Decision Table & Boundary Checks)
# ---------------------------------------------------------------------------

def test_s1_sku_harmonization_decision_table() -> None:
    catalog = {"VND6204ZZ": "ENG-BRG-6204-01", "BRG620401": "ENG-BRG-6204-01"}

    # Exact match
    assert resolve_supplier_sku("ENG-BRG-6204-01", "ENG-BRG-6204-01") == ("ENG-BRG-6204-01", "EXACT_MATCH", 1.0)
    # Hyphen normalized
    assert resolve_supplier_sku("ENGBRG620401", "ENG-BRG-6204-01") == ("ENG-BRG-6204-01", "HYPHEN_NORMALIZED", 0.98)
    # Vendor prefix stripped (<= 8 chars)
    assert resolve_supplier_sku("ACME-ENG-BRG-6204-01", "ENG-BRG-6204-01") == ("ENG-BRG-6204-01", "VENDOR_PREFIX_STRIPPED", 0.96)
    # Catalog alias
    assert resolve_supplier_sku("VND-6204-ZZ", None, catalog_map=catalog) == ("ENG-BRG-6204-01", "VENDOR_CATALOG_ALIAS", 0.95)
    # Transposition guard
    part_t, meth_t, conf_t = resolve_supplier_sku("ENG-BRG-6240-01", "ENG-BRG-6204-01")
    assert part_t == "ENG-BRG-6240-01" and meth_t == "NUMERIC_TRANSPOSITION_SUSPECTED" and conf_t < 0.70
    # Revision mismatch guard
    part_r, meth_r, conf_r = resolve_supplier_sku("ENG-BRG-6204-02", "ENG-BRG-6204-01")
    assert part_r == "ENG-BRG-6204-02" and meth_r == "REVISION_MISMATCH_SUSPECTED" and conf_r < 0.85
    # Dimension mismatch guard (M12 vs M6)
    assert resolve_supplier_sku("BOLT-M12-100", "BOLT-M6-100")[1] == "UNRESOLVED"
    # Similar but distinct suffix length / unknown
    assert resolve_supplier_sku("COMPLETELY-DIFFERENT-99", "ENG-BRG-6204-01") == ("COMPLETELY-DIFFERENT-99", "UNRESOLVED", 0.0)


# ---------------------------------------------------------------------------
# 4. UOM Harmonization (BVA, Conversions, Synonym Targets, Missing Factors)
# ---------------------------------------------------------------------------

def test_s1_uom_harmonization_conversions_and_synonym_targets() -> None:
    # Count UOMs targeting EA synonyms from 10_uom_synonyms.yml (UNIT, SET, PCS)
    assert normalize_uom_quantity(1.0, "DZN", "EA") == 12.0
    assert normalize_uom_quantity(1.0, "DZN", "UNIT") == 12.0
    assert normalize_uom_quantity(1.0, "GROSS", "SET") == 144.0
    assert normalize_uom_quantity(2.0, "PAIR", "UNIT") == 4.0
    assert normalize_uom_quantity(1.0, "TH", "PCS") == 1000.0

    # Round-trip & direction consistency
    assert normalize_uom_quantity(2.5, "KG", "G") == 2500.0
    assert normalize_uom_quantity(2500.0, "G", "KG") == 2.5
    assert normalize_uom_quantity(1.5, "MT", "KG") == 1500.0
    assert normalize_uom_quantity(1500.0, "KG", "MT") == 1.5
    assert normalize_uom_quantity(2.0, "LTR", "ML") == 2000.0
    assert normalize_uom_quantity(2000.0, "ML", "LTR") == 2.0
    assert normalize_uom_quantity(3.0, "MTR", "MM") == 3000.0
    assert normalize_uom_quantity(3000.0, "MM", "MTR") == 3.0
    assert normalize_uom_quantity(10.0, "LB", "KG") == pytest.approx(4.54, abs=0.01)

    # Missing conversion factor (unit_weight_kg <= 0 or None) for weight <-> EA must not echo unscaled qty
    assert normalize_uom_quantity(3.0, "MT", "EA", unit_weight_kg=0.0) == 0.0
    assert normalize_uom_quantity(5.0, "KG", "EA", unit_weight_kg=None) == 0.0
    assert normalize_uom_quantity(5.0, "EA", "KG", unit_weight_kg=0.0) == 0.0

    # Zero & negative boundaries
    assert normalize_uom_quantity(0.0, "BOX_100", "EA") == 0.0
    assert normalize_uom_quantity(-1.0, "BOX_100", "EA") == 0.0
    assert normalize_uom_quantity(None, "BOX_100", "EA") == 0.0


# ---------------------------------------------------------------------------
# 5. Date Harmonization (BVA, Leap Years, Serials, Epochs, Ambiguity, TZ)
# ---------------------------------------------------------------------------

def test_s1_date_harmonization_bva_and_edge_cases() -> None:
    # Leap year vs non-leap year
    assert parse_asn_date("29/02/2024", "DD/MM/YYYY") == date(2024, 2, 29)
    assert parse_asn_date("29/02/2025", "DD/MM/YYYY") is None
    assert parse_asn_date("31/04/2026", "DD/MM/YYYY") is None

    # Ambiguous date honors supplier preference
    assert parse_asn_date("04/07/2026", "DD/MM/YYYY") == date(2026, 7, 4)
    assert parse_asn_date("04/07/2026", "MM/DD/YYYY") == date(2026, 4, 7)

    # Excel serial boundaries [35000, 65000]
    assert parse_asn_date("34999") is None
    assert parse_asn_date("35000") == date(1995, 10, 28)
    assert parse_asn_date("65000") == date(2077, 12, 16)
    assert parse_asn_date("65001") is None

    # Unix epoch bounds [2000..2050]
    assert parse_asn_date("946684800") == date(2000, 1, 1)
    assert parse_asn_date("946598400") is None  # 1999-12-31

    # Missing & timezone-bearing ISO strings
    assert parse_asn_date(None) is None
    assert parse_asn_date("   ") is None
    assert parse_asn_date("2026-10-15T23:45:00+05:30") == date(2026, 10, 15)


# ---------------------------------------------------------------------------
# 6. Exception Management & Persistence After Restart
# ---------------------------------------------------------------------------

def test_s1_persistent_workspace_restart_preserves_empty_dates_and_leading_zeros(tmp_path) -> None:
    """Reproduces BUG-001: ingesting ASN with omitted dates or leading zeros must survive restart."""
    db_file = str(tmp_path / "persist.duckdb")
    raw_dir = str(tmp_path / "raw")

    c1 = TonoplastClient(data_dir=raw_dir, db_path=db_file, demo_mode=False)
    c1.bootstrap_schema_and_data()

    po_rep = validate_and_prepare_table(
        pd.DataFrame([{"po_number": "0008801", "internal_part_num": "006204", "ordered_qty": "100", "ordered_uom": "EA"}]),
        "PURCHASE_ORDER_LINES",
    )
    asn_rep = validate_and_prepare_table(
        pd.DataFrame([{"po_number_ref": "0008801", "raw_supplier_sku": "006204", "raw_shipped_qty": "100", "raw_shipped_uom": "EA"}]),
        "ASN_LINES_RAW",
    )
    c1.ingest_table("PURCHASE_ORDER_LINES", po_rep.dataframe)
    c1.ingest_table("ASN_LINES_RAW", asn_rep.dataframe)
    c1.approve_harmonization_override(
        asn_line_id="ASN-UPL-00001",
        resolved_part_num="006204",
        normalized_qty=100.0,
        normalized_uom="EA",
        normalized_eta_date="2026-10-12",
    )
    c1.close()

    # Restart new client against the same persisted directory
    c2 = TonoplastClient(data_dir=raw_dir, db_path=db_file, demo_mode=False)
    try:
        c2.bootstrap_schema_and_data()
        assert c2.tables["PURCHASE_ORDER_LINES"].iloc[0]["po_number"] == "0008801"
        assert c2.tables["ASN_LINES_RAW"].iloc[0]["raw_supplier_sku"] == "006204"
        assert c2.tables["ASN_LINES_RAW"].iloc[0]["raw_eta_date"] == ""
        _, chain_valid = c2.get_verified_audit_ledger()
        assert chain_valid is True
    finally:
        c2.close()


def test_s1_override_failure_is_atomic_and_returns_400_for_invalid_date(tmp_path) -> None:
    """Reproduces BUG-003: invalid override ETA must not mutate audit ledger or CSVs, and API returns 400/422."""
    app = create_app(data_dir=str(tmp_path), db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as client:
        c = app.state.client
        c.bootstrap_schema_and_data()
        assert len(c.tables["AUDIT_LOG_LEDGER"]) == 0
        assert len(c.tables["ASN_PLANNER_OVERRIDES"]) == 0

        res = client.post(
            "/api/v1/overrides",
            json={
                "asn_line_id": "ASN-BAD-1",
                "resolved_part_num": "PART-1",
                "normalized_qty": 10.0,
                "normalized_uom": "EA",
                "normalized_eta_date": "not-a-date",
                "action": "PLANNER_APPROVED_EXPEDITE",
                "user": "qa",
            },
        )
        assert res.status_code in (400, 422), res.text
        assert len(c.tables["AUDIT_LOG_LEDGER"]) == 0
        assert len(c.tables["ASN_PLANNER_OVERRIDES"]) == 0
        assert not (tmp_path / "audit_log_ledger.csv").exists()


# ---------------------------------------------------------------------------
# 7. True ATP Calculations
# ---------------------------------------------------------------------------

def test_s1_true_atp_edge_cases(tmp_path) -> None:
    c = TonoplastClient(data_dir=str(tmp_path), db_path=":memory:", demo_mode=False)
    try:
        c.bootstrap_schema_and_data()
        c.ingest_table(
            "ITEM_MASTER",
            pd.DataFrame(
                [
                    {"internal_part_num": p, "part_description": p, "part_category": "C", "base_uom": "EA",
                     "standard_pack_size_ea": 1.0, "unit_weight_kg": 1.0, "standard_cost": 100.0,
                     "safety_stock_qty": 0.0, "planned_lead_time_days": 5.0, "criticality_class": "A"}
                    for p in ("P-NORM", "P-OVER", "P-NEG", "P-DUP", "P-MISSING-INV")
                ]
            ),
            persist_csv=False,
        )
        now = datetime.now()
        c.ingest_table(
            "WAREHOUSE_INVENTORY_LEDGER",
            pd.DataFrame(
                [
                    {"ledger_id": "L1", "facility_code": "F1", "storage_bin_id": "B1", "internal_part_num": "P-NORM",
                     "erp_system_on_hand_qty": 100.0, "wms_physical_counted_qty": 80.0, "allocated_to_prod_qty": 20.0,
                     "quality_hold_qty": 10.0, "last_cycle_count_ts": now},
                    {"ledger_id": "L2", "facility_code": "F1", "storage_bin_id": "B2", "internal_part_num": "P-OVER",
                     "erp_system_on_hand_qty": 50.0, "wms_physical_counted_qty": 40.0, "allocated_to_prod_qty": 35.0,
                     "quality_hold_qty": 20.0, "last_cycle_count_ts": now},
                    {"ledger_id": "L3", "facility_code": "F1", "storage_bin_id": "B3", "internal_part_num": "P-NEG",
                     "erp_system_on_hand_qty": -10.0, "wms_physical_counted_qty": -5.0, "allocated_to_prod_qty": 0.0,
                     "quality_hold_qty": 0.0, "last_cycle_count_ts": now},
                    {"ledger_id": "L4", "facility_code": "F1", "storage_bin_id": "B4", "internal_part_num": "P-DUP",
                     "erp_system_on_hand_qty": 30.0, "wms_physical_counted_qty": 30.0, "allocated_to_prod_qty": 5.0,
                     "quality_hold_qty": 5.0, "last_cycle_count_ts": now},
                    {"ledger_id": "L5", "facility_code": "F1", "storage_bin_id": "B5", "internal_part_num": "P-DUP",
                     "erp_system_on_hand_qty": 20.0, "wms_physical_counted_qty": 20.0, "allocated_to_prod_qty": 0.0,
                     "quality_hold_qty": 10.0, "last_cycle_count_ts": now},
                ]
            ),
            persist_csv=False,
        )
        inv = c.compute_analytical_marts()["inventory_mart"]
        by_lid = {r["ledger_id"]: r for r in inv.to_dict(orient="records")}

        assert by_lid["L1"]["phantom_inventory_qty"] == 20.0
        assert by_lid["L1"]["true_pickable_atp_qty"] == 50.0
        # Overallocated clamps at 0.0
        assert by_lid["L2"]["true_pickable_atp_qty"] == 0.0
        # Negative physical stock clamps at 0.0
        assert by_lid["L3"]["true_pickable_atp_qty"] == 0.0
        assert by_lid["L3"]["phantom_inventory_qty"] == 0.0
        # Duplicated bin rows for P-DUP sum cleanly to 20 + 10 = 30
        assert by_lid["L4"]["true_pickable_atp_qty"] == 20.0
        assert by_lid["L5"]["true_pickable_atp_qty"] == 10.0
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 8. BOM Calculations (Circular, Deep Recursion, Historical Archive Leak)
# ---------------------------------------------------------------------------

def test_s1_bom_circular_deep_and_historical_archive_isolation(tmp_path) -> None:
    c = TonoplastClient(data_dir=str(tmp_path), db_path=":memory:", demo_mode=False)
    try:
        c.bootstrap_schema_and_data()
        # Chain of 12 levels + cycle A -> B -> A
        parts = [f"N-{i}" for i in range(13)] + ["CYC-A", "CYC-B"]
        c.ingest_table(
            "ITEM_MASTER",
            pd.DataFrame(
                [
                    {"internal_part_num": p, "part_description": p, "part_category": "C", "base_uom": "EA",
                     "standard_pack_size_ea": 1.0, "unit_weight_kg": 1.0, "standard_cost": 10.0,
                     "safety_stock_qty": 0.0, "planned_lead_time_days": 5.0, "criticality_class": "A"}
                    for p in parts
                ]
            ),
            persist_csv=False,
        )
        bom_rows = [
            {"bom_id": f"B-{i}", "parent_part_num": f"N-{i}", "component_part_num": f"N-{i+1}",
             "qty_per_assembly": 1.0, "scrap_allowance_pct": 0.0, "bom_level": i + 1, "assembly_station_code": "S1"}
            for i in range(12)
        ] + [
            {"bom_id": "BC-1", "parent_part_num": "CYC-A", "component_part_num": "CYC-B",
             "qty_per_assembly": 1.0, "scrap_allowance_pct": 0.0, "bom_level": 1, "assembly_station_code": "S1"},
            {"bom_id": "BC-2", "parent_part_num": "CYC-B", "component_part_num": "CYC-A",
             "qty_per_assembly": 1.0, "scrap_allowance_pct": 0.0, "bom_level": 2, "assembly_station_code": "S1"},
        ]
        c.ingest_table("BILL_OF_MATERIALS", pd.DataFrame(bom_rows), persist_csv=False)
        now = datetime.now()
        c.ingest_table(
            "PRODUCTION_SCHEDULES",
            pd.DataFrame(
                [
                    {"schedule_id": "S-DEEP", "assembly_line_id": "L-DEEP", "assembly_line_name": "Deep",
                     "parent_part_num": "N-0", "scheduled_start_ts": now, "scheduled_end_ts": now,
                     "planned_output_units": 10.0, "finished_unit_value": 100.0, "downtime_burn_rate_hr": 10.0,
                     "schedule_status": "SCHEDULED_ACTIVE"},
                    {"schedule_id": "S-CYC", "assembly_line_id": "L-CYC", "assembly_line_name": "Cycle",
                     "parent_part_num": "CYC-A", "scheduled_start_ts": now, "scheduled_end_ts": now,
                     "planned_output_units": 10.0, "finished_unit_value": 100.0, "downtime_burn_rate_hr": 10.0,
                     "schedule_status": "SCHEDULED_ACTIVE"},
                ]
            ),
            persist_csv=False,
        )
        # Historical archive ASN referencing an open PO must NOT inflate active inbound supply
        c.ingest_table(
            "PURCHASE_ORDER_LINES",
            pd.DataFrame(
                [{"po_line_id": "PO-1-1", "po_number": "PO-1", "line_number": 1, "supplier_id": "SUP-1",
                  "internal_part_num": "CYC-B", "ordered_qty": 10.0, "ordered_uom": "EA", "unit_price": 10.0,
                  "order_date": "2026-10-01", "promised_delivery_date": "2026-10-12", "po_line_status": "OPEN"}]
            ),
            persist_csv=False,
        )
        c.ingest_table(
            "ASN_LINES_RAW",
            pd.DataFrame(
                [{"asn_line_id": "ASN-ARC-1", "asn_number": "ASN-ARC", "supplier_id": "SUP-1",
                  "po_number_ref": "PO-1", "po_line_number_ref": 1, "raw_supplier_sku": "CYC-B",
                  "raw_shipped_qty": 10.0, "raw_shipped_uom": "EA", "raw_shipment_date": "2026-09-01",
                  "raw_eta_date": "2026-09-02", "carrier_name": "C", "vehicle_lorry_no": "V",
                  "source_format": "CSV", "legacy_etl_status": "HISTORICAL_ARCHIVE", "anomaly_type": "CLEAN",
                  "ingested_at": now}]
            ),
            persist_csv=False,
        )

        bom_df = c.compute_analytical_marts()["bom_risk_mart"]
        deep_levels = sorted(bom_df[bom_df["assembly_line_id"] == "L-DEEP"]["bom_level"].tolist())
        # Cycle completes cleanly without infinite loop and depth caps at 10
        assert deep_levels == list(range(1, 11))

        cyc_row = bom_df[(bom_df["assembly_line_id"] == "L-CYC") & (bom_df["component_part_num"] == "CYC-B")].iloc[0]
        assert cyc_row["harmonized_inbound_qty"] == 0.0
        assert cyc_row["true_net_deficit_qty"] == 10.0
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 9. Three-Way AP Reconciliation (PO Line Mismatch & Tolerance Boundaries)
# ---------------------------------------------------------------------------

def test_s1_ap_nonexistent_po_line_and_tolerance_boundaries(tmp_path) -> None:
    c = TonoplastClient(data_dir=str(tmp_path), db_path=":memory:", demo_mode=False)
    try:
        c.bootstrap_schema_and_data()
        c.ingest_table(
            "ITEM_MASTER",
            pd.DataFrame(
                [{"internal_part_num": "SKU-1", "part_description": "Widget", "part_category": "C", "base_uom": "EA",
                  "standard_pack_size_ea": 1.0, "unit_weight_kg": 1.0, "standard_cost": 100.0,
                  "safety_stock_qty": 0.0, "planned_lead_time_days": 5.0, "criticality_class": "A"}]
            ),
            persist_csv=False,
        )
        c.ingest_table(
            "PURCHASE_ORDER_LINES",
            pd.DataFrame(
                [{"po_line_id": "PO-1-1", "po_number": "PO-1", "line_number": 1, "supplier_id": "SUP-1",
                  "internal_part_num": "SKU-1", "ordered_qty": 10.0, "ordered_uom": "EA", "unit_price": 100.0,
                  "order_date": "2026-10-01", "promised_delivery_date": "2026-10-12", "po_line_status": "OPEN"}]
            ),
            persist_csv=False,
        )
        now = datetime.now()
        c.ingest_table(
            "SUPPLIER_INVOICES",
            pd.DataFrame(
                [
                    # References existing PO-1, but non-existent line 99 -> must flag UNMATCHED_PO, NOT CLEAN_3WAY_MATCH!
                    {"invoice_line_id": "IL-BADLINE", "invoice_number": "INV-99", "invoice_date": "2026-10-15",
                     "supplier_id": "SUP-1", "po_number_ref": "PO-1", "po_line_number_ref": 99,
                     "grn_number_ref": "GRN-99", "raw_supplier_sku": "SKU-1", "billed_qty": 10.0,
                     "billed_uom": "EA", "billed_unit_price": 100.0, "billed_line_amount": 1000.0,
                     "grn_received_qty": 10.0, "invoice_status": "PENDING_AP_AUDIT", "ingested_at": now},
                    # Within 0.01 rounding tolerance -> CLEAN_3WAY_MATCH
                    {"invoice_line_id": "IL-TOL-OK", "invoice_number": "INV-TOL-1", "invoice_date": "2026-10-15",
                     "supplier_id": "SUP-1", "po_number_ref": "PO-1", "po_line_number_ref": 1,
                     "grn_number_ref": "GRN-1", "raw_supplier_sku": "SKU-1", "billed_qty": 5.0,
                     "billed_uom": "EA", "billed_unit_price": 100.002, "billed_line_amount": 500.01,
                     "grn_received_qty": 10.0, "invoice_status": "PENDING_AP_AUDIT", "ingested_at": now},
                    # Exceeds 0.01 tolerance -> RATE_ABOVE_PO
                    {"invoice_line_id": "IL-TOL-BAD", "invoice_number": "INV-TOL-2", "invoice_date": "2026-10-15",
                     "supplier_id": "SUP-1", "po_number_ref": "PO-1", "po_line_number_ref": 1,
                     "grn_number_ref": "GRN-1", "raw_supplier_sku": "SKU-1", "billed_qty": 5.0,
                     "billed_uom": "EA", "billed_unit_price": 100.02, "billed_line_amount": 500.10,
                     "grn_received_qty": 10.0, "invoice_status": "PENDING_AP_AUDIT", "ingested_at": now},
                ]
            ),
            persist_csv=False,
        )
        ap = c.compute_analytical_marts()["ap_reconciliation_mart"]
        by_id = {r["invoice_line_id"]: r for r in ap.to_dict(orient="records")}

        assert by_id["IL-BADLINE"]["ap_verdict"] == "UNMATCHED_PO"
        assert by_id["IL-BADLINE"]["disputed_cash_amount"] == 1000.0
        assert by_id["IL-TOL-OK"]["ap_verdict"] == "CLEAN_3WAY_MATCH"
        assert by_id["IL-TOL-BAD"]["ap_verdict"] == "RATE_ABOVE_PO"
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 10. Audit Ledger (Tampering, Deletion, Reordering, Invalid Hash)
# ---------------------------------------------------------------------------

def test_s1_audit_ledger_tamper_delete_reorder_and_invalid_hash(tmp_path) -> None:
    c = TonoplastClient(data_dir=str(tmp_path), db_path=":memory:", demo_mode=False)
    try:
        c.bootstrap_schema_and_data()
        c.approve_harmonization_override("ASN-1", "PART-1", 10.0, "EA", "2026-10-12")
        c.approve_harmonization_override("ASN-2", "PART-2", 20.0, "EA", "2026-10-13")
        c.approve_harmonization_override("ASN-3", "PART-3", 30.0, "EA", "2026-10-14")

        df_orig, ok = c.get_verified_audit_ledger()
        assert ok is True and len(df_orig) == 3

        # 1. Modify record payload -> chain fails
        df_mod = df_orig.copy()
        df_mod.loc[1, "normalized_qty"] = 999.0
        c.tables["AUDIT_LOG_LEDGER"] = df_mod
        _, ok_mod = c.get_verified_audit_ledger()
        assert ok_mod is False

        # 2. Delete middle record -> chain fails
        c.tables["AUDIT_LOG_LEDGER"] = df_orig.iloc[[0, 2]].reset_index(drop=True)
        _, ok_del = c.get_verified_audit_ledger()
        assert ok_del is False

        # 3. Reorder records -> chain fails
        c.tables["AUDIT_LOG_LEDGER"] = df_orig.iloc[[1, 0, 2]].reset_index(drop=True)
        _, ok_ord = c.get_verified_audit_ledger()
        assert ok_ord is False

        # 4. Invalid hash string -> chain fails
        df_bad_hash = df_orig.copy()
        df_bad_hash.loc[2, "sha256_hash"] = "deadbeef"
        c.tables["AUDIT_LOG_LEDGER"] = df_bad_hash
        _, ok_hash = c.get_verified_audit_ledger()
        assert ok_hash is False
    finally:
        c.close()
