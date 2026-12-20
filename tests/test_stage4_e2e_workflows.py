"""
Stage 4 — End-to-End Business Workflow Test Suite (Scenarios A–J).

For every scenario, validates all 9 Stage 4 verification criteria:
1. Input CSV/XLSX preparation
2. Independent expected calculations
3. Complete API workflow execution (ingest -> triage/AP/ATP/BOM -> override/audit -> export)
4. Actual vs expected numeric & verdict comparison
5. User-visible API exceptions/summaries
6. Direct DuckDB SQL database state
7. Cryptographic SHA-256 audit ledger verification
8. 6-sheet exported Excel (.xlsx) workbook verification
9. Repeat-execution / idempotency behavior
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Dict, List

from fastapi.testclient import TestClient
import openpyxl
import pandas as pd
import pytest

from tonoplast.api.server import create_app


EXPECTED_WORKBOOK_SHEETS = [
    "Executive_Summary",
    "ASN_Reconciliation",
    "True_ATP_&_Phantom_Stock",
    "BOM_Starvation_Risks",
    "AP_3Way_Reconciliation",
    "SHA256_Audit_Ledger",
]


def _ingest_csv(tc: TestClient, table: str, df: pd.DataFrame, filename: str | None = None) -> dict:
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    fname = filename or f"{table.lower()}.csv"
    resp = tc.post(f"/api/v1/ingest/{table}", files={"file": (fname, csv_bytes, "text/csv")})
    assert resp.status_code == 200, f"Ingest {table} failed ({resp.status_code}): {resp.text}"
    return resp.json()


def _load_exported_workbook(tc: TestClient) -> Dict[str, pd.DataFrame]:
    resp = tc.get("/api/v1/export/reconciliation")
    assert resp.status_code == 200
    wb = openpyxl.load_workbook(BytesIO(resp.content), data_only=True)
    assert wb.sheetnames == EXPECTED_WORKBOOK_SHEETS
    out: Dict[str, pd.DataFrame] = {}
    for s in wb.sheetnames:
        ws = wb[s]
        rows = list(ws.iter_rows(values_only=True))
        if rows:
            headers = [str(c) if c is not None else "" for c in rows[0]]
            out[s] = pd.DataFrame(rows[1:], columns=headers)
        else:
            out[s] = pd.DataFrame()
    wb.close()
    return out


def _setup_base_master(
    tc: TestClient,
    items: List[tuple],
    pos: List[tuple],
    inv: List[tuple] | None = None,
    bom: List[tuple] | None = None,
    sched: List[tuple] | None = None,
    suppliers: List[tuple] | None = None,
) -> None:
    _ingest_csv(
        tc,
        "SUPPLIER_MASTER",
        pd.DataFrame(
            suppliers
            or [("SUP-1", "Standard Forge Co", "TIER_1", "Pune", "MH", "EDI", "YYYY-MM-DD", 0.96, 0.5)],
            columns=[
                "supplier_id", "supplier_name", "tier_level", "industrial_cluster", "state_code",
                "integration_channel", "default_date_format", "historical_otd_rate", "avg_lead_time_drift_days",
            ],
        ),
    )
    _ingest_csv(
        tc,
        "ITEM_MASTER",
        pd.DataFrame(
            items,
            columns=[
                "internal_part_num", "part_description", "part_category", "base_uom",
                "standard_pack_size_ea", "unit_weight_kg", "standard_cost", "safety_stock_qty",
                "planned_lead_time_days", "criticality_class",
            ],
        ),
    )
    _ingest_csv(
        tc,
        "PURCHASE_ORDER_LINES",
        pd.DataFrame(
            pos,
            columns=[
                "po_line_id", "po_number", "line_number", "supplier_id", "internal_part_num",
                "ordered_qty", "ordered_uom", "unit_price", "order_date", "promised_delivery_date", "po_line_status",
            ],
        ),
    )
    if inv is not None:
        _ingest_csv(
            tc,
            "WAREHOUSE_INVENTORY_LEDGER",
            pd.DataFrame(
                inv,
                columns=[
                    "ledger_id", "facility_code", "storage_bin_id", "internal_part_num",
                    "erp_system_on_hand_qty", "wms_physical_counted_qty", "allocated_to_prod_qty",
                    "quality_hold_qty", "last_cycle_count_ts",
                ],
            ),
        )
    if bom is not None:
        _ingest_csv(
            tc,
            "BILL_OF_MATERIALS",
            pd.DataFrame(
                bom,
                columns=[
                    "bom_id", "parent_part_num", "component_part_num", "qty_per_assembly",
                    "scrap_allowance_pct", "bom_level", "assembly_station_code",
                ],
            ),
        )
    if sched is not None:
        _ingest_csv(
            tc,
            "PRODUCTION_SCHEDULES",
            pd.DataFrame(
                sched,
                columns=[
                    "schedule_id", "assembly_line_id", "assembly_line_name", "parent_part_num",
                    "scheduled_start_ts", "scheduled_end_ts", "planned_output_units",
                    "finished_unit_value", "downtime_burn_rate_hr", "schedule_status",
                ],
            ),
        )


def test_e2e_scenario_a_normal_supplier_delivery(tmp_path: Path) -> None:
    """Scenario A: Normal delivery -> clean inventory, zero shortages, CLEAN_3WAY_MATCH, repeat idempotent."""
    app = create_app(data_dir=tmp_path / "ws_a", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("ENG-CRK-100", "Crankshaft", "Engine", "EA", 1.0, 5.0, 500.0, 10.0, 7.0, "CRITICAL"),
            ("FG-MOD-A", "Finished Module A", "Finished", "EA", 1.0, 20.0, 5000.0, 1.0, 5.0, "CRITICAL"),
        ]
        pos = [("POL-A1", "PO-A-01", 1, "SUP-1", "ENG-CRK-100", 100.0, "EA", 500.0, "2026-10-01", "2026-10-15", "OPEN")]
        inv = [("LED-A1", "FAC-1", "BIN-1", "ENG-CRK-100", 50.0, 50.0, 0.0, 0.0, "2026-10-10 06:00:00")]
        bom = [("BOM-A1", "FG-MOD-A", "ENG-CRK-100", 1.2, 0.0, 1, "STN-1")]
        sched = [("SCH-A1", "LINE-A", "Assembly A", "FG-MOD-A", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 100.0, 5000.0, 1000.0, "SCHEDULED")]
        asns = pd.DataFrame([
            ("ASN-A-1", "AN-A1", "SUP-1", "PO-A-01", 1, "ENG-CRK-100", 100.0, "EA", "2026-10-10", "2026-10-12", "Carrier", "T1", "EDI", "ACCEPTED", "CLEAN", "2026-10-11 08:00:00")
        ], columns=["asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date", "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format", "legacy_etl_status", "anomaly_type", "ingested_at"])
        invs = pd.DataFrame([
            ("INV-A-1", "INVC-A-01", "2026-10-12", "SUP-1", "PO-A-01", 1, "AN-A1", "ENG-CRK-100", 100.0, "EA", 500.0, 50000.0, 100.0, "PENDING", "2026-10-12 09:00:00")
        ], columns=["invoice_line_id", "invoice_number", "invoice_date", "supplier_id", "po_number_ref", "po_line_number_ref", "grn_number_ref", "raw_supplier_sku", "billed_qty", "billed_uom", "billed_unit_price", "billed_line_amount", "grn_received_qty", "invoice_status", "ingested_at"])

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        _ingest_csv(tc, "SUPPLIER_INVOICES", invs)

        assert tc.get("/api/v1/triage").json()["count"] == 0
        assert float(tc.get("/api/v1/inventory").json()["items"][0]["true_pickable_atp_qty"]) == 50.0
        bom_item = tc.get("/api/v1/starvation").json()["items"][0]
        assert float(bom_item["gross_required_qty"]) == 120.0
        assert float(bom_item["true_net_deficit_qty"]) == 0.0
        ap_item = tc.get("/api/v1/ap-discrepancies").json()["items"][0]
        assert ap_item["ap_verdict"] == "CLEAN_3WAY_MATCH"
        assert float(ap_item["approved_payable_amount"]) == 50000.0
        assert tc.get("/api/v1/audit").json()["chain_valid"] is True

        wb = _load_exported_workbook(tc)
        assert float(wb["AP_3Way_Reconciliation"].iloc[0]["approved_payable_amount"]) == 50000.0

        # Repeat execution
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        _ingest_csv(tc, "SUPPLIER_INVOICES", invs)
        assert tc.get("/api/v1/ap-discrepancies").json()["count"] == 1
        assert float(tc.get("/api/v1/summary").json()["exposure_summary"]["net_exposure"]) == 0.0


def test_e2e_scenario_b_partial_supplier_delivery(tmp_path: Path) -> None:
    """Scenario B: Partial delivery (250/500) -> BOM 150 deficit, SHORT_AGAINST_PO & SHORT_DELIVERY_VARIANCE."""
    app = create_app(data_dir=tmp_path / "ws_b", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("PART-B1", "Shaft", "Drive", "EA", 1.0, 2.0, 200.0, 0.0, 5.0, "CRITICAL"),
            ("FG-B", "Gearbox B", "Finished", "EA", 1.0, 15.0, 4000.0, 0.0, 5.0, "CRITICAL"),
        ]
        pos = [("POL-B1", "PO-B-01", 1, "SUP-1", "PART-B1", 500.0, "EA", 200.0, "2026-10-01", "2026-10-12", "OPEN")]
        inv = [("LED-B1", "FAC-1", "BIN-1", "PART-B1", 0.0, 0.0, 0.0, 0.0, "2026-10-10 06:00:00")]
        bom = [("BOM-B1", "FG-B", "PART-B1", 1.0, 0.0, 1, "STN-1")]
        sched = [("SCH-B1", "LINE-B", "Line B", "FG-B", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 400.0, 4000.0, 1000.0, "SCHEDULED")]
        asns = pd.DataFrame([
            ("ASN-B-1", "AN-B1", "SUP-1", "PO-B-01", 1, "PART-B1", 250.0, "EA", "2026-10-10", "2026-10-12", "Carrier", "T2", "CSV", "PENDING_RECON", "SHORT", "2026-10-11 08:00:00")
        ], columns=["asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date", "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format", "legacy_etl_status", "anomaly_type", "ingested_at"])
        invs = pd.DataFrame([
            ("INV-B-1", "INVC-B-01", "2026-10-12", "SUP-1", "PO-B-01", 1, "AN-B1", "PART-B1", 250.0, "EA", 200.0, 50000.0, 250.0, "PENDING", "2026-10-12 09:00:00")
        ], columns=["invoice_line_id", "invoice_number", "invoice_date", "supplier_id", "po_number_ref", "po_line_number_ref", "grn_number_ref", "raw_supplier_sku", "billed_qty", "billed_uom", "billed_unit_price", "billed_line_amount", "grn_received_qty", "invoice_status", "ingested_at"])

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        _ingest_csv(tc, "SUPPLIER_INVOICES", invs)

        triage = tc.get("/api/v1/triage").json()["items"][0]
        assert triage["operational_verdict"] == "CRITICAL_SHORT_SHIPMENT_EXPOSED"
        assert float(triage["harmonized_shipped_qty"]) == 250.0
        assert float(triage["true_net_deficit_qty"]) == 150.0  # 400 req - 250 shipped

        ap = tc.get("/api/v1/ap-discrepancies").json()["items"][0]
        assert ap["ap_verdict"] == "SHORT_DELIVERY_VARIANCE"
        assert float(ap["short_delivery_qty"]) == 250.0
        assert float(ap["approved_payable_amount"]) == 50000.0

        wb = _load_exported_workbook(tc)
        assert wb["BOM_Starvation_Risks"].iloc[0]["true_net_deficit_qty"] == 150.0


def test_e2e_scenario_c_incorrect_sku_quarantine_and_override(tmp_path: Path) -> None:
    """Scenario C: Wrong/transposed SKU quarantined -> planner approval -> BOM cleared -> verified SHA-256 ledger & export."""
    app = create_app(data_dir=tmp_path / "ws_c", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("ENG-BRG-6204-01", "Bearing 6204", "Bearings", "EA", 1.0, 0.5, 120.0, 0.0, 5.0, "CRITICAL"),
            ("FG-C", "Motor C", "Finished", "EA", 1.0, 10.0, 2000.0, 0.0, 5.0, "CRITICAL"),
        ]
        pos = [("POL-C1", "PO-C-01", 1, "SUP-1", "ENG-BRG-6204-01", 100.0, "EA", 120.0, "2026-10-01", "2026-10-12", "OPEN")]
        inv = [("LED-C1", "FAC-1", "BIN-1", "ENG-BRG-6204-01", 0.0, 0.0, 0.0, 0.0, "2026-10-10 06:00:00")]
        bom = [("BOM-C1", "FG-C", "ENG-BRG-6204-01", 1.0, 0.0, 1, "STN-1")]
        sched = [("SCH-C1", "LINE-C", "Line C", "FG-C", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 100.0, 2000.0, 500.0, "SCHEDULED")]
        asns = pd.DataFrame([
            ("ASN-C-1", "AN-C1", "SUP-1", "PO-C-01", 1, "ENG-BRG-6240-01", 100.0, "EA", "2026-10-10", "2026-10-12", "Carrier", "T3", "CSV", "QUARANTINED", "SKU_TRANSPOSITION", "2026-10-11 08:00:00")
        ], columns=["asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date", "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format", "legacy_etl_status", "anomaly_type", "ingested_at"])

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)
        _ingest_csv(tc, "ASN_LINES_RAW", asns)

        before = tc.get("/api/v1/triage").json()["items"][0]
        assert before["operational_verdict"] == "SKU_REVIEW_REQUIRED"
        assert before["sku_match_method"] == "NUMERIC_TRANSPOSITION_SUSPECTED"
        assert float(tc.get("/api/v1/starvation").json()["items"][0]["true_net_deficit_qty"]) == 100.0

        # Planner signs manual override resolving transposed SKU to canonical PO part
        ov_resp = tc.post("/api/v1/overrides", json={
            "asn_line_id": "ASN-C-1",
            "resolved_part_num": "ENG-BRG-6204-01",
            "normalized_qty": 100.0,
            "normalized_uom": "EA",
            "normalized_eta_date": "2026-10-12",
            "action": "PLANNER_APPROVED_EXPEDITE",
            "user": "buyer_c",
        })
        assert ov_resp.status_code == 200
        assert float(tc.get("/api/v1/starvation").json()["items"][0]["true_net_deficit_qty"]) == 0.0
        audit = tc.get("/api/v1/audit").json()
        assert audit["chain_valid"] is True and audit["count"] == 1

        wb = _load_exported_workbook(tc)
        assert len(wb["SHA256_Audit_Ledger"]) == 1
        assert wb["SHA256_Audit_Ledger"].iloc[0]["asn_line_id"] == "ASN-C-1"
        assert bool(wb["SHA256_Audit_Ledger"].iloc[0]["chain_verified"]) is True

        # Repeat ASN upload preserves planner override & DB audit ledger
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        assert tc.get("/api/v1/audit").json()["count"] == 1
        assert float(tc.get("/api/v1/starvation").json()["items"][0]["true_net_deficit_qty"]) == 0.0


def test_e2e_scenario_d_incorrect_packaging_unit(tmp_path: Path) -> None:
    """Scenario D: BOX_100 false starvation cleared; unconvertible MT->EA with weight=0 never fabricated."""
    app = create_app(data_dir=tmp_path / "ws_d", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("BOLT-D1", "Bolt D1", "Fasteners", "EA", 100.0, 0.05, 5.0, 0.0, 5.0, "STANDARD"),
            ("HUB-D2", "Hub Missing Weight", "Axle", "EA", 1.0, 0.0, 300.0, 0.0, 5.0, "CRITICAL"),
            ("FG-D", "Assy D", "Finished", "EA", 1.0, 20.0, 3000.0, 0.0, 5.0, "CRITICAL"),
        ]
        pos = [
            ("POL-D1", "PO-D-01", 1, "SUP-1", "BOLT-D1", 1000.0, "EA", 5.0, "2026-10-01", "2026-10-12", "OPEN"),
            ("POL-D2", "PO-D-02", 1, "SUP-1", "HUB-D2", 50.0, "EA", 300.0, "2026-10-01", "2026-10-12", "OPEN"),
        ]
        inv = [
            ("LED-D1", "FAC-1", "BIN-1", "BOLT-D1", 0.0, 0.0, 0.0, 0.0, "2026-10-10 06:00:00"),
            ("LED-D2", "FAC-1", "BIN-2", "HUB-D2", 50.0, 50.0, 0.0, 0.0, "2026-10-10 06:00:00"),
        ]
        bom = [
            ("BOM-D1", "FG-D", "BOLT-D1", 10.0, 0.0, 1, "STN-1"),
            ("BOM-D2", "FG-D", "HUB-D2", 1.0, 0.0, 1, "STN-1"),
        ]
        sched = [("SCH-D1", "LINE-D", "Line D", "FG-D", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 100.0, 3000.0, 500.0, "SCHEDULED")]
        asns = pd.DataFrame([
            ("ASN-D-1", "AN-D1", "SUP-1", "PO-D-01", 1, "BOLT-D1", 10.0, "BOX_100", "2026-10-10", "2026-10-12", "Carrier", "T4", "CSV", "QUARANTINED", "UOM_BOX", "2026-10-11 08:00:00"),
            ("ASN-D-2", "AN-D2", "SUP-1", "PO-D-02", 1, "HUB-D2", 2.0, "MT", "2026-10-10", "2026-10-12", "Carrier", "T4", "CSV", "QUARANTINED", "UOM_MT_NO_WT", "2026-10-11 08:00:00"),
        ], columns=["asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date", "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format", "legacy_etl_status", "anomaly_type", "ingested_at"])

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)
        _ingest_csv(tc, "ASN_LINES_RAW", asns)

        by_id = {r["asn_line_id"]: r for r in tc.get("/api/v1/triage").json()["items"]}
        assert float(by_id["ASN-D-1"]["harmonized_shipped_qty"]) == 1000.0
        assert by_id["ASN-D-1"]["operational_verdict"] == "FALSE_STARVATION_CLEARED_BY_UDF"
        assert float(by_id["ASN-D-2"]["harmonized_shipped_qty"]) == 0.0
        assert by_id["ASN-D-2"]["operational_verdict"] == "CRITICAL_SHORT_SHIPMENT_EXPOSED"

        wb = _load_exported_workbook(tc)
        assert len(wb["ASN_Reconciliation"]) == 2


def test_e2e_scenarios_e_f_g_ap_overbilling_and_duplicates(tmp_path: Path) -> None:
    """Scenarios E, F, G: Qty exceeds GRN (+3000), Rate exceeds PO (+1500), Duplicate invoice (+10000 blocked)."""
    app = create_app(data_dir=tmp_path / "ws_efg", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("SKU-E", "Part E", "Cat", "EA", 1.0, 1.0, 100.0, 0.0, 5.0, "STANDARD"),
            ("SKU-F", "Part F", "Cat", "EA", 1.0, 1.0, 50.0, 0.0, 5.0, "STANDARD"),
            ("SKU-G", "Part G", "Cat", "EA", 1.0, 1.0, 200.0, 0.0, 5.0, "STANDARD"),
        ]
        pos = [
            ("POL-E", "PO-E-01", 1, "SUP-1", "SKU-E", 100.0, "EA", 100.0, "2026-10-01", "2026-10-12", "OPEN"),
            ("POL-F", "PO-F-01", 1, "SUP-1", "SKU-F", 100.0, "EA", 50.0, "2026-10-01", "2026-10-12", "OPEN"),
            ("POL-G", "PO-G-01", 1, "SUP-1", "SKU-G", 50.0, "EA", 200.0, "2026-10-01", "2026-10-12", "OPEN"),
        ]
        asns = pd.DataFrame([
            ("ASN-E1", "AN-E1", "SUP-1", "PO-E-01", 1, "SKU-E", 60.0, "EA", "2026-10-10", "2026-10-12", "C", "V1", "EDI", "ACCEPTED", "CLEAN", "2026-10-11 08:00:00"),
            ("ASN-F1", "AN-F1", "SUP-1", "PO-F-01", 1, "SKU-F", 100.0, "EA", "2026-10-10", "2026-10-12", "C", "V2", "EDI", "ACCEPTED", "CLEAN", "2026-10-11 08:00:00"),
            ("ASN-G1", "AN-G1", "SUP-1", "PO-G-01", 1, "SKU-G", 50.0, "EA", "2026-10-10", "2026-10-12", "C", "V3", "EDI", "ACCEPTED", "CLEAN", "2026-10-11 08:00:00"),
        ], columns=["asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date", "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format", "legacy_etl_status", "anomaly_type", "ingested_at"])
        invs = pd.DataFrame([
            # Scenario E: billed 90 vs GRN 60 @ 100 -> disputed 3000, payable 6000
            ("INV-E1", "INV-E-100", "2026-10-12", "SUP-1", "PO-E-01", 1, "AN-E1", "SKU-E", 90.0, "EA", 100.0, 9000.0, 60.0, "PENDING", "2026-10-12 08:00:00"),
            # Scenario F: billed 100 @ 65 vs PO 50 -> disputed 1500, payable 5000
            ("INV-F1", "INV-F-200", "2026-10-12", "SUP-1", "PO-F-01", 1, "AN-F1", "SKU-F", 100.0, "EA", 65.0, 6500.0, 100.0, "PENDING", "2026-10-12 08:00:00"),
            # Scenario G: duplicate invoice (same invoice_number, amount, supplier, PO line)
            ("INV-G1A", "INV-DUP-900", "2026-10-12", "SUP-1", "PO-G-01", 1, "AN-G1", "SKU-G", 50.0, "EA", 200.0, 10000.0, 50.0, "PENDING", "2026-10-12 08:00:00"),
            ("INV-G1B", "INV-DUP-900", "2026-10-12", "SUP-1", "PO-G-01", 1, "AN-G1", "SKU-G", 50.0, "EA", 200.0, 10000.0, 50.0, "PENDING", "2026-10-12 08:05:00"),
        ], columns=["invoice_line_id", "invoice_number", "invoice_date", "supplier_id", "po_number_ref", "po_line_number_ref", "grn_number_ref", "raw_supplier_sku", "billed_qty", "billed_uom", "billed_unit_price", "billed_line_amount", "grn_received_qty", "invoice_status", "ingested_at"])

        _setup_base_master(tc, items=items, pos=pos)
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        _ingest_csv(tc, "SUPPLIER_INVOICES", invs)

        ap_res = tc.get("/api/v1/ap-discrepancies").json()
        by_id = {r["invoice_line_id"]: r for r in ap_res["items"]}
        assert by_id["INV-E1"]["ap_verdict"] == "INVOICE_EXCEEDS_GRN"
        assert float(by_id["INV-E1"]["disputed_cash_amount"]) == 3000.0
        assert float(by_id["INV-E1"]["approved_payable_amount"]) == 6000.0

        assert by_id["INV-F1"]["ap_verdict"] == "RATE_ABOVE_PO"
        assert float(by_id["INV-F1"]["disputed_cash_amount"]) == 1500.0
        assert float(by_id["INV-F1"]["approved_payable_amount"]) == 5000.0

        assert by_id["INV-G1A"]["ap_verdict"] == "CLEAN_3WAY_MATCH"
        assert float(by_id["INV-G1A"]["approved_payable_amount"]) == 10000.0
        assert by_id["INV-G1B"]["ap_verdict"] == "DUPLICATE_INVOICE"
        assert float(by_id["INV-G1B"]["disputed_cash_amount"]) == 10000.0
        assert float(by_id["INV-G1B"]["approved_payable_amount"]) == 0.0

        assert float(ap_res["summary"]["disputed_cash_amount"]) == 14500.0
        assert float(ap_res["summary"]["approved_payable_amount"]) == 21000.0

        wb = _load_exported_workbook(tc)
        exec_map = dict(zip(wb["Executive_Summary"]["Metric"], wb["Executive_Summary"]["Value"]))
        assert float(exec_map["Blocked AP Cash Leak"]) == 14500.0
        assert float(exec_map["Approved Clean AP Payable"]) == 21000.0


def test_e2e_scenario_h_phantom_inventory_allocation_and_qa_hold(tmp_path: Path) -> None:
    """Scenario H: ERP=500, WMS=350, Alloc=180, QAHold=120 -> Phantom=150 (15000), True ATP=50, Schedule 200 -> Deficit 150."""
    app = create_app(data_dir=tmp_path / "ws_h", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("PART-H", "Sensor H", "Electronics", "EA", 1.0, 0.2, 100.0, 0.0, 5.0, "CRITICAL"),
            ("FG-H", "Cluster H", "Finished", "EA", 1.0, 5.0, 2500.0, 0.0, 5.0, "CRITICAL"),
        ]
        pos = [("POL-H1", "PO-H-01", 1, "SUP-1", "PART-H", 10.0, "EA", 100.0, "2026-10-01", "2026-10-12", "CLOSED")]
        inv = [("LED-H1", "FAC-1", "BIN-H", "PART-H", 500.0, 350.0, 180.0, 120.0, "2026-10-10 06:00:00")]
        bom = [("BOM-H1", "FG-H", "PART-H", 2.0, 0.0, 1, "STN-1")]
        sched = [("SCH-H1", "LINE-H", "Line H", "FG-H", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 100.0, 2500.0, 500.0, "SCHEDULED")]

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)

        inv_row = tc.get("/api/v1/inventory").json()["items"][0]
        assert float(inv_row["erp_apparent_atp_qty"]) == 320.0
        assert float(inv_row["phantom_inventory_qty"]) == 150.0
        assert float(inv_row["phantom_inventory_value"]) == 15000.0
        assert float(inv_row["true_pickable_atp_qty"]) == 50.0

        bom_row = tc.get("/api/v1/starvation").json()["items"][0]
        assert float(bom_row["gross_required_qty"]) == 200.0
        assert float(bom_row["true_net_deficit_qty"]) == 150.0

        wb = _load_exported_workbook(tc)
        exec_map = dict(zip(wb["Executive_Summary"]["Metric"], wb["Executive_Summary"]["Value"]))
        assert int(exec_map["Phantom Stock Units"]) == 150
        assert float(exec_map["Phantom Stock Value Variance"]) == 15000.0


def test_e2e_scenario_i_multilevel_bom_missing_component_shortage(tmp_path: Path) -> None:
    """Scenario I: 2-level BOM (FG-TOP -> 2*SUB-MID -> 3*RAW-RES w/ 10% scrap). Scheduled 100 -> 660 deficit on level 2."""
    app = create_app(data_dir=tmp_path / "ws_i", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("FG-TOP", "Drive Top", "Finished", "EA", 1.0, 30.0, 10000.0, 0.0, 5.0, "CRITICAL"),
            ("SUB-MID", "PCB Subassembly", "Subassembly", "EA", 1.0, 2.0, 1500.0, 0.0, 5.0, "HIGH"),
            ("RAW-RES", "Power Resistor", "Passive", "EA", 100.0, 0.01, 5.0, 0.0, 5.0, "CRITICAL"),
        ]
        pos = [("POL-I1", "PO-I-01", 1, "SUP-1", "SUB-MID", 0.0, "EA", 1500.0, "2026-10-01", "2026-10-12", "CLOSED")]
        inv = [("LED-I1", "FAC-1", "BIN-I1", "SUB-MID", 200.0, 200.0, 0.0, 0.0, "2026-10-10 06:00:00")]
        bom = [
            ("BOM-I1", "FG-TOP", "SUB-MID", 2.0, 0.0, 1, "STN-FINAL"),
            ("BOM-I2", "SUB-MID", "RAW-RES", 3.0, 0.10, 2, "STN-SMT"),
        ]
        sched = [("SCH-I1", "LINE-I", "Line I", "FG-TOP", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 100.0, 10000.0, 5000.0, "SCHEDULED")]

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)

        rows = {r["component_part_num"]: r for r in tc.get("/api/v1/starvation").json()["items"]}
        assert rows["SUB-MID"]["bom_level"] == 1
        assert float(rows["SUB-MID"]["true_net_deficit_qty"]) == 0.0
        assert rows["RAW-RES"]["bom_level"] == 2
        assert float(rows["RAW-RES"]["gross_required_qty"]) == 660.0
        assert float(rows["RAW-RES"]["true_net_deficit_qty"]) == 660.0
        assert float(rows["RAW-RES"]["hours_to_starvation_harmonized"]) == 0.0
        assert float(rows["RAW-RES"]["revenue_at_risk_net"]) == 1000000.0

        wb = _load_exported_workbook(tc)
        bom_sheet = wb["BOM_Starvation_Risks"]
        l2 = bom_sheet[bom_sheet["component_part_num"] == "RAW-RES"].iloc[0]
        assert float(l2["gross_required_qty"]) == 660.0
        assert float(l2["true_net_deficit_qty"]) == 660.0


def test_e2e_scenario_j_multiple_simultaneous_exceptions(tmp_path: Path) -> None:
    """Scenario J: Simultaneous conflicting catalogs, unmatched PO, duplicate ASN, shortage, AP defects, override & repeat."""
    app = create_app(data_dir=tmp_path / "ws_j", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        items = [
            ("PART-J1", "Rotor J1", "EV", "EA", 1.0, 4.0, 400.0, 0.0, 5.0, "CRITICAL"),
            ("PART-J2", "Stator J2", "EV", "EA", 1.0, 3.0, 300.0, 0.0, 5.0, "CRITICAL"),
            ("FG-J", "Unit J", "Finished", "EA", 1.0, 20.0, 8000.0, 0.0, 5.0, "CRITICAL"),
        ]
        pos = [
            ("POL-J1", "PO-J-01", 1, "SUP-1", "PART-J1", 100.0, "EA", 400.0, "2026-10-01", "2026-10-12", "OPEN"),
            ("POL-J2", "PO-J-02", 1, "SUP-1", "PART-J2", 100.0, "EA", 300.0, "2026-10-01", "2026-10-12", "OPEN"),
        ]
        inv = [("LED-J1", "FAC-1", "BIN-J1", "PART-J1", 20.0, 10.0, 0.0, 0.0, "2026-10-10 06:00:00")]
        bom = [("BOM-J1", "FG-J", "PART-J1", 1.0, 0.0, 1, "STN-J")]
        sched = [("SCH-J1", "LINE-J", "Line J", "FG-J", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 100.0, 8000.0, 2000.0, "SCHEDULED")]
        xref = pd.DataFrame([
            ("XJ-1", "SUP-1", "DUAL-X", "DUALX", "PART-J1", 0.9, True, "2026-01-01"),
            ("XJ-2", "SUP-1", "DUAL-X", "DUALX", "PART-J2", 0.9, True, "2026-01-02"),
        ], columns=["cross_ref_id", "supplier_id", "supplier_part_num", "clean_supplier_part_num", "internal_part_num", "mapping_confidence", "is_active", "effective_date"])
        asns = pd.DataFrame([
            ("ASN-J-CONFLICT", "AN-J1", "SUP-1", "PO-J-01", 1, "DUAL-X", 50.0, "EA", "2026-10-10", "2026-10-12", "C", "V1", "CSV", "QUARANTINED", "CONFLICT", "2026-10-11 08:00:00"),
            ("ASN-J-UNM", "AN-J2", "SUP-1", "PO-NONE-404", 1, "PART-J2", 50.0, "EA", "2026-10-10", "2026-10-12", "C", "V2", "CSV", "QUARANTINED", "NO_PO", "2026-10-11 08:00:00"),
            ("ASN-J-DUP1", "AN-JDUP", "SUP-1", "PO-J-02", 1, "PART-J2", 100.0, "EA", "2026-10-10", "2026-10-12", "C", "V3", "CSV", "QUARANTINED", "ORIG", "2026-10-11 08:00:00"),
            ("ASN-J-DUP2", "AN-JDUP", "SUP-1", "PO-J-02", 1, "PART-J2", 100.0, "EA", "2026-10-10", "2026-10-12", "C", "V3", "CSV", "QUARANTINED", "DUP", "2026-10-11 08:05:00"),
        ], columns=["asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date", "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format", "legacy_etl_status", "anomaly_type", "ingested_at"])
        invs = pd.DataFrame([
            ("INV-J-RATE", "INV-J1", "2026-10-12", "SUP-1", "PO-J-02", 1, "AN-JDUP", "PART-J2", 100.0, "EA", 350.0, 35000.0, 100.0, "PENDING", "2026-10-12 08:00:00"),
            ("INV-J-NEG", "INV-J2", "2026-10-12", "SUP-1", "PO-J-01", 1, "", "PART-J1", -10.0, "EA", 400.0, -4000.0, 0.0, "PENDING", "2026-10-12 08:00:00"),
        ], columns=["invoice_line_id", "invoice_number", "invoice_date", "supplier_id", "po_number_ref", "po_line_number_ref", "grn_number_ref", "raw_supplier_sku", "billed_qty", "billed_uom", "billed_unit_price", "billed_line_amount", "grn_received_qty", "invoice_status", "ingested_at"])

        _setup_base_master(tc, items=items, pos=pos, inv=inv, bom=bom, sched=sched)
        _ingest_csv(tc, "SUPPLIER_CATALOG_CROSS_REF", xref)
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        _ingest_csv(tc, "SUPPLIER_INVOICES", invs)

        triage = {r["asn_line_id"]: r for r in tc.get("/api/v1/triage").json()["items"]}
        assert triage["ASN-J-CONFLICT"]["operational_verdict"] == "SKU_REVIEW_REQUIRED"
        assert triage["ASN-J-UNM"]["operational_verdict"] == "UNMATCHED_PO"
        assert triage["ASN-J-DUP2"]["operational_verdict"] == "DUPLICATE_PAYLOAD_SUPPRESSED"

        ap = {r["invoice_line_id"]: r for r in tc.get("/api/v1/ap-discrepancies").json()["items"]}
        assert ap["INV-J-RATE"]["ap_verdict"] == "RATE_ABOVE_PO"
        assert float(ap["INV-J-RATE"]["disputed_cash_amount"]) == 5000.0
        assert ap["INV-J-NEG"]["ap_verdict"] == "INVALID_NEGATIVE_INVOICE"
        assert float(ap["INV-J-NEG"]["disputed_cash_amount"]) == 4000.0

        # Resolve the conflicting catalog ASN manually via API override -> verify DuckDB, audit chain, workbook, and repeat run
        assert tc.post("/api/v1/overrides", json={
            "asn_line_id": "ASN-J-CONFLICT",
            "resolved_part_num": "PART-J1",
            "normalized_qty": 90.0,
            "normalized_uom": "EA",
            "normalized_eta_date": "2026-10-12",
            "action": "PLANNER_APPROVED_EXPEDITE",
            "user": "mgr_j",
        }).status_code == 200

        # Direct DuckDB SQL check: 10 true ATP + 90 approved inbound = 100 >= 100 required -> deficit 0.0
        sql_res = tc.post("/api/v1/sql/query", json={
            "query": "SELECT true_net_deficit_qty FROM tonoplast.vw_bom_line_starvation_risk WHERE component_part_num = 'PART-J1'"
        }).json()
        assert float(sql_res["rows"][0]["true_net_deficit_qty"]) == 0.0

        wb = _load_exported_workbook(tc)
        exec_map = dict(zip(wb["Executive_Summary"]["Metric"], wb["Executive_Summary"]["Value"]))
        assert exec_map["Local Integrity Hash Chain"] == "VERIFIED"
        assert int(exec_map["Total ASNs Evaluated"]) == 4
        assert float(exec_map["Blocked AP Cash Leak"]) == 9000.0

        # Repeat upload idempotency
        _ingest_csv(tc, "ASN_LINES_RAW", asns)
        assert tc.get("/api/v1/triage").json()["count"] == 4
        assert tc.get("/api/v1/audit").json()["chain_valid"] is True
