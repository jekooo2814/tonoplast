"""
Deterministic Stage 2 Supplier Chaos Dataset & Independent Golden Truth Generator.

Seed: 20261220
Covers all 20 Stage 2 corruption/chaos scenarios using 100% synthetic anonymized fixtures.
Run via: .\\.venv\\Scripts\\python.exe qa/generate_stage2_chaos.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Dict, List

import openpyxl
import pandas as pd

SEED = 20261220
ROOT = Path(__file__).resolve().parent
DATASETS_DIR = ROOT / "datasets"
WS_DIR = DATASETS_DIR / "chaos_workspace"
FILES_DIR = DATASETS_DIR / "ingestion_files"
GOLDEN_DIR = ROOT / "golden_results"


def build_sku_matching_golden() -> List[Dict[str, Any]]:
    """32 curated + deterministic chaos SKU cases testing precision, recall, and safety."""
    catalog_single = {
        "6204ZZ": "ENG-BRG-6204-01",
        "FBD6204ZZ": "ENG-BRG-6204-01",
        "HSRHEL34": "TRN-GER-HEL-34",
        "FAST06M": "STD-BLT-M6-01",
    }
    cases: List[Dict[str, Any]] = [
        # --- Expected Positive Auto-Resolutions (should_auto_resolve=True) ---
        {"id": "SKU-01", "scenario": "exact", "raw_sku": "ENG-BRG-6204-01", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-02", "scenario": "case_whitespace", "raw_sku": " eng-brg-6204-01 ", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-03", "scenario": "hyphen_stripped", "raw_sku": "ENGBRG620401", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-04", "scenario": "vendor_prefix", "raw_sku": "VND-ENG-BRG-6204-01", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-05", "scenario": "supplier_sku_naming_catalog", "raw_sku": "HSR-HEL-34", "po_sku": "TRN-GER-HEL-34", "catalog": catalog_single, "should_auto_resolve": True, "expected_sku": "TRN-GER-HEL-34"},
        {"id": "SKU-06", "scenario": "catalog_only_no_po", "raw_sku": "6204-ZZ", "po_sku": None, "catalog": catalog_single, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-07", "scenario": "typo_single_char_jw", "raw_sku": "FBD6204Z", "po_sku": None, "catalog": catalog_single, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-08", "scenario": "typo_po_char_swap_non_digit", "raw_sku": "ENG-BRG-6204-O1", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-BRG-6204-01"},
        {"id": "SKU-09", "scenario": "zero_pad_rev", "raw_sku": "ENG-CRK-42CR-1", "po_sku": "ENG-CRK-42CR-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-CRK-42CR-01"},
        {"id": "SKU-10", "scenario": "material_token_alias", "raw_sku": "ENGCRK42CRMO", "po_sku": "ENG-CRK-42CR-01", "catalog": {}, "should_auto_resolve": True, "expected_sku": "ENG-CRK-42CR-01"},

        # --- Expected Flagged / Unresolved for Human Review (should_auto_resolve=False) ---
        # NOTE: Do NOT reward unsafe auto-matches; safe quarantine is a True Negative (TN)!
        {"id": "SKU-11", "scenario": "transposed_digits", "raw_sku": "ENG-BRG-6240-01", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-12", "scenario": "revision_mismatch", "raw_sku": "ENG-CRK-42CR-02", "po_sku": "ENG-CRK-42CR-01", "catalog": {}, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-13", "scenario": "dimension_conflict_po", "raw_sku": "FAST-12-M", "po_sku": "FAST-06-M", "catalog": {}, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-14", "scenario": "dimension_conflict_catalog", "raw_sku": "FAST-12-M", "po_sku": None, "catalog": catalog_single, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-15", "scenario": "unknown_no_po", "raw_sku": "TOTALLY-UNKNOWN-999", "po_sku": None, "catalog": catalog_single, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-16", "scenario": "sku_mismatch_different_part_same_prefix", "raw_sku": "ENG-GASKET-ALUM", "po_sku": "ENG-CRK-5140-01", "catalog": {}, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-17", "scenario": "sku_mismatch_different_part_no_digits", "raw_sku": "TRN-SEAL-VITON", "po_sku": "TRN-SHF-SPL-08", "catalog": {}, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-18", "scenario": "blank_sku", "raw_sku": "", "po_sku": "ENG-BRG-6204-01", "catalog": {}, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-19", "scenario": "po_catalog_contradiction", "raw_sku": "6204ZZ", "po_sku": "AXL-HUB-DUC-14", "catalog": catalog_single, "should_auto_resolve": False, "expected_sku": None},
        {"id": "SKU-20", "scenario": "transposed_vs_catalog", "raw_sku": "FBD6420ZZ", "po_sku": None, "catalog": {"FBD6204ZZ": "ENG-BRG-6204-01"}, "should_auto_resolve": False, "expected_sku": None},
    ]

    # Add 12 deterministic seeded synthetic cases (6 positive variations, 6 negative mismatches)
    rng = random.Random(SEED)
    families = ["HYD", "BRK", "ELC", "PMP"]
    comps = ["VLV", "CAL", "SNS", "RTR"]
    for idx in range(6):
        fam = families[idx % len(families)]
        cmp_ = comps[idx % len(comps)]
        num = rng.randint(1000, 8999)
        canonical = f"{fam}-{cmp_}-{num}-01"
        # Positive: hyphen-dropped + vendor prefix
        prefix = rng.choice(["VND", "SUPX", "MFG"])
        cases.append({
            "id": f"SKU-SEED-POS-{idx+1:02d}",
            "scenario": "seeded_vendor_prefix_hyphen",
            "raw_sku": f"{prefix}-{fam}{cmp_}{num}01",
            "po_sku": canonical,
            "catalog": {},
            "should_auto_resolve": True,
            "expected_sku": canonical,
        })
        # Negative: wrong component type sharing only family prefix
        other_cmp = comps[(idx + 1) % len(comps)]
        cases.append({
            "id": f"SKU-SEED-NEG-{idx+1:02d}",
            "scenario": "seeded_wrong_component_same_family",
            "raw_sku": f"{fam}-{other_cmp}-CUSTOM-XB",
            "po_sku": canonical,
            "catalog": {},
            "should_auto_resolve": False,
            "expected_sku": None,
        })

    return cases


def build_numeric_parsing_golden() -> List[Dict[str, Any]]:
    """18 numeric/decimal/thousand/currency/corrupted numeric expectations."""
    return [
        {"id": "NUM-01", "raw": "1250.5", "expected": 1250.5, "valid": True, "note": "Standard US float"},
        {"id": "NUM-02", "raw": "1,250.50", "expected": 1250.5, "valid": True, "note": "US thousand comma + dot decimal"},
        {"id": "NUM-03", "raw": "1,250", "expected": 1250.0, "valid": True, "note": "US thousand comma integer"},
        {"id": "NUM-04", "raw": "12,5", "expected": 12.5, "valid": True, "note": "EU comma decimal 1 digit"},
        {"id": "NUM-05", "raw": "125,75", "expected": 125.75, "valid": True, "note": "EU comma decimal 2 digits"},
        {"id": "NUM-06", "raw": "0,125", "expected": 0.125, "valid": True, "note": "EU comma decimal leading zero"},
        {"id": "NUM-07", "raw": "1.250,50", "expected": 1250.5, "valid": True, "note": "EU dot thousand + comma decimal"},
        {"id": "NUM-08", "raw": "1.250.000,75", "expected": 1250000.75, "valid": True, "note": "Multi-dot EU thousands + comma decimal"},
        {"id": "NUM-09", "raw": "1.250.000", "expected": 1250000.0, "valid": True, "note": "Multi-dot EU integer thousands"},
        {"id": "NUM-10", "raw": "1,25,000.50", "expected": 125000.5, "valid": True, "note": "Indian lakh/crore grouping"},
        {"id": "NUM-11", "raw": "1 250,50", "expected": 1250.5, "valid": True, "note": "ISO/FR space thousands + comma decimal"},
        {"id": "NUM-12", "raw": "1'250.50", "expected": 1250.5, "valid": True, "note": "Swiss apostrophe thousands"},
        {"id": "NUM-13", "raw": "$1,250.50", "expected": 1250.5, "valid": True, "note": "USD currency prefix"},
        {"id": "NUM-14", "raw": "EUR 1.250,50", "expected": 1250.5, "valid": True, "note": "ISO currency code + EU format"},
        {"id": "NUM-15", "raw": "-50.25", "expected": -50.25, "valid": True, "note": "Negative numeric value preserved in ingestion parsing"},
        {"id": "NUM-16", "raw": "N/A", "expected": None, "valid": False, "note": "Invalid non-numeric string"},
        {"id": "NUM-17", "raw": "#REF!", "expected": None, "valid": False, "note": "Excel formula error string"},
        {"id": "NUM-18", "raw": "", "expected": None, "valid": False, "note": "Blank numeric string"},
    ]


def build_chaos_workspace() -> Dict[str, Any]:
    """Generates a coherent, multi-table chaos workspace + independent reconciliation golden answers."""
    WS_DIR.mkdir(parents=True, exist_ok=True)
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)

    suppliers = pd.DataFrame([
        ("SUP-CH-01", "Alpha Forge Works", "TIER_2", "Pune", "MH", "CSV", "DD/MM/YYYY", 0.88, 1.5),
        ("SUP-CH-02", "EuroGasket GmbH", "TIER_2", "Stuttgart", "DE", "XLSX", "DD/MM/YYYY", 0.91, 2.0),
        ("SUP-CH-03", "Midwest Precision Inc", "TIER_1", "Detroit", "MI", "EDI", "MM/DD/YYYY", 0.96, 0.5),
    ], columns=[
        "supplier_id", "supplier_name", "tier_level", "industrial_cluster", "state_code",
        "integration_channel", "default_date_format", "historical_otd_rate", "avg_lead_time_drift_days",
    ])

    items = pd.DataFrame([
        ("PART-BRG-100", "Deep Groove Bearing", "Bearings", "EA", 100.0, 0.25, 120.0, 50.0, 7.0, "CRITICAL"),
        ("PART-GSK-200", "MLS Cylinder Gasket", "Seals", "EA", 50.0, 0.10, 80.0, 20.0, 5.0, "STANDARD"),
        ("PART-SHF-300", "Precision Drive Shaft", "Drivetrain", "EA", 10.0, 2.50, 450.0, 10.0, 10.0, "CRITICAL"),
        ("PART-CRK-5140-01", "Forged Crankshaft 5140", "Engine", "EA", 4.0, 12.0, 1800.0, 5.0, 14.0, "CRITICAL"),
        ("FG-ENG-900", "Complete Engine Unit", "Finished", "EA", 1.0, 85.0, 9500.0, 2.0, 5.0, "CRITICAL"),
    ], columns=[
        "internal_part_num", "part_description", "part_category", "base_uom",
        "standard_pack_size_ea", "unit_weight_kg", "standard_cost", "safety_stock_qty",
        "planned_lead_time_days", "criticality_class",
    ])

    bom = pd.DataFrame([
        ("BOM-CH-01", "FG-ENG-900", "PART-BRG-100", 2.0, 0.0, 1, "STN-01"),
        ("BOM-CH-02", "FG-ENG-900", "PART-CRK-5140-01", 1.0, 0.0, 1, "STN-01"),
    ], columns=[
        "bom_id", "parent_part_num", "component_part_num", "qty_per_assembly",
        "scrap_allowance_pct", "bom_level", "assembly_station_code",
    ])

    pos = pd.DataFrame([
        ("POL-CH-01", "PO-CH-01", 1, "SUP-CH-01", "PART-BRG-100", 100.0, "EA", 120.0, "2026-10-01", "2026-11-10", "OPEN"),
        ("POL-CH-02", "PO-CH-02", 1, "SUP-CH-02", "PART-BRG-100", 50.0, "EA", 120.0, "2026-10-01", "2026-11-10", "OPEN"),
        ("POL-CH-03", "PO-CH-03", 1, "SUP-CH-01", "PART-SHF-300", 20.0, "EA", 450.0, "2026-10-01", "2026-11-10", "OPEN"),
        ("POL-CH-04", "PO-CH-04", 1, "SUP-CH-03", "PART-CRK-5140-01", 10.0, "EA", 1800.0, "2026-10-01", "2026-11-10", "OPEN"),
        ("POL-CH-05", "PO-CH-05", 1, "SUP-CH-02", "PART-GSK-200", 20.0, "EA", 80.0, "2026-10-01", "2026-11-10", "OPEN"),
    ], columns=[
        "po_line_id", "po_number", "line_number", "supplier_id", "internal_part_num",
        "ordered_qty", "ordered_uom", "unit_price", "order_date", "promised_delivery_date", "po_line_status",
    ])

    # Scenario 16: Conflicting catalogues
    # - SUP-CH-02 has TWO contradictory mappings for DUAL-SKU-99 (-> PART-BRG-100 AND -> PART-GSK-200)
    # - SUP-CH-01 has supplier-specific SPEC-X1 -> PART-SHF-300, whereas GLOBAL has SPEC-X1 -> PART-BRG-100
    # - SUP-CH-01 maps ALIAS-GSK-200 -> PART-GSK-200 (used to trigger SKU mismatch when billed/shipped against PART-BRG-100 PO!)
    xref = pd.DataFrame([
        ("XR-01", "SUP-CH-02", "DUAL-SKU-99", "DUALSKU99", "PART-BRG-100", 0.95, True, "2026-01-01"),
        ("XR-02", "SUP-CH-02", "DUAL-SKU-99", "DUALSKU99", "PART-GSK-200", 0.95, True, "2026-01-02"),
        ("XR-03", "SUP-CH-01", "SPEC-X1", "SPECX1", "PART-SHF-300", 0.98, True, "2026-01-01"),
        ("XR-04", "GLOBAL", "SPEC-X1", "SPECX1", "PART-BRG-100", 0.90, True, "2026-01-01"),
        ("XR-05", "SUP-CH-01", "ALIAS-GSK-200", "ALIASGSK200", "PART-GSK-200", 0.95, True, "2026-01-01"),
    ], columns=[
        "cross_ref_id", "supplier_id", "supplier_part_num", "clean_supplier_part_num",
        "internal_part_num", "mapping_confidence", "is_active", "effective_date",
    ])

    inv = pd.DataFrame([
        ("LED-01", "FAC-01", "BIN-A1", "PART-BRG-100", 500.0, 400.0, 150.0, 50.0, "2026-10-12 06:00:00"),
        ("LED-02", "FAC-01", "BIN-A2", "PART-GSK-200", 10.0, -10.0, 20.0, 5.0, "2026-10-12 06:00:00"),
        ("LED-03", "FAC-01", "BIN-B1", "PART-CRK-5140-01", 10.0, 10.0, 0.0, 0.0, "2026-10-12 06:00:00"),
    ], columns=[
        "ledger_id", "facility_code", "storage_bin_id", "internal_part_num",
        "erp_system_on_hand_qty", "wms_physical_counted_qty", "allocated_to_prod_qty",
        "quality_hold_qty", "last_cycle_count_ts",
    ])

    sched = pd.DataFrame([
        ("SCH-CH-01", "LINE-A", "Main Line", "FG-ENG-900", "2026-10-12 08:00:00", "2026-10-14 08:00:00", 200.0, 9500.0, 15000.0, "SCHEDULED"),
    ], columns=[
        "schedule_id", "assembly_line_id", "assembly_line_name", "parent_part_num",
        "scheduled_start_ts", "scheduled_end_ts", "planned_output_units",
        "finished_unit_value", "downtime_burn_rate_hr", "schedule_status",
    ])

    ts = "2026-10-12 07:00:00"
    ts2 = "2026-10-12 07:05:00"
    asns = pd.DataFrame([
        # Exact match + short vs PO + ambiguous DD/MM/YYYY date
        ("ASN-CH-01", "AN-01", "SUP-CH-01", "PO-CH-01", 1, "PART-BRG-100", 12.5, "EA", "10/10/2026", "10/11/2026", "Carrier", "V1", "CSV", "QUARANTINED", "AMBIGUOUS_DATE_AND_SHORT", ts),
        # Conflicting catalog (DUAL-SKU-99 -> PART-BRG-100 & PART-GSK-200): MUST flag for review, NOT pick arbitrarily
        ("ASN-CH-02", "AN-02", "SUP-CH-02", "PO-CH-02", 1, "DUAL-SKU-99", 50.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V2", "CSV", "QUARANTINED", "CATALOG_CONFLICT", ts),
        # Supplier-specific vs GLOBAL precedence (SUP-CH-01 SPEC-X1 -> PART-SHF-300 wins over GLOBAL PART-BRG-100)
        ("ASN-CH-03", "AN-03", "SUP-CH-01", "PO-CH-03", 1, "SPEC-X1", 20.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V3", "CSV", "QUARANTINED", "SUPPLIER_SPECIFIC_CATALOG", ts),
        # Catalog SKU vs PO SKU mismatch (ALIAS-GSK-200 resolves to PART-GSK-200 while PO-CH-01 ordered PART-BRG-100!)
        ("ASN-CH-04", "AN-04", "SUP-CH-01", "PO-CH-01", 1, "ALIAS-GSK-200", 10.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V4", "CSV", "QUARANTINED", "SKU_PO_MISMATCH", ts),
        # Negative quantity
        ("ASN-CH-05", "AN-05", "SUP-CH-01", "PO-CH-01", 1, "PART-BRG-100", -25.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V5", "CSV", "QUARANTINED", "NEGATIVE_QTY", ts),
        # Duplicate ASN transmission (pair)
        ("ASN-CH-06", "AN-DUP", "SUP-CH-02", "PO-CH-05", 1, "PART-GSK-200", 20.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V6", "CSV", "QUARANTINED", "ORIGINAL_TX", ts),
        ("ASN-CH-07", "AN-DUP", "SUP-CH-02", "PO-CH-05", 1, "PART-GSK-200", 20.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V6", "CSV", "QUARANTINED", "DUPLICATE_TX", ts2),
        # Missing PO + Invalid supplier + Invalid date (31/02/2026)
        ("ASN-CH-08", "AN-08", "SUP-GHOST-999", "PO-MISSING-404", 1, "PART-BRG-100", 10.0, "EA", "10/10/2026", "31/02/2026", "Carrier", "V8", "CSV", "QUARANTINED", "MISSING_PO_INVALID_SUP_DATE", ts),
        # Unrelated component sharing prefix with PO-CH-04 (PART-CRK-5140-01 vs PART-GASKET-ALUM) -> MUST stay UNRESOLVED/SKU_REVIEW_REQUIRED
        ("ASN-CH-09", "AN-09", "SUP-CH-03", "PO-CH-04", 1, "PART-GASKET-ALUM", 10.0, "EA", "2026-10-10", "2026-11-10", "Carrier", "V9", "CSV", "QUARANTINED", "PREFIX_FALSE_MATCH_TRAP", ts),
    ], columns=[
        "asn_line_id", "asn_number", "supplier_id", "po_number_ref", "po_line_number_ref",
        "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom", "raw_shipment_date",
        "raw_eta_date", "carrier_name", "vehicle_lorry_no", "source_format",
        "legacy_etl_status", "anomaly_type", "ingested_at",
    ])

    invoices = pd.DataFrame([
        # Clean 3-way match against PO-CH-03 / ASN-CH-03 (20 EA @ 450)
        ("INV-CH-01", "INV-2026-101", "2026-10-12", "SUP-CH-01", "PO-CH-03", 1, "AN-03", "SPEC-X1", 20.0, "EA", 450.0, 9000.0, 20.0, "PENDING", ts),
        # Duplicate invoice against PO-CH-05 / ASN-CH-06 (20 EA @ 80)
        ("INV-CH-02A", "INV-DUP-102", "2026-10-12", "SUP-CH-02", "PO-CH-05", 1, "AN-DUP", "PART-GSK-200", 20.0, "EA", 80.0, 1600.0, 20.0, "PENDING", ts),
        ("INV-CH-02B", "INV-DUP-102", "2026-10-12", "SUP-CH-02", "PO-CH-05", 1, "AN-DUP", "PART-GSK-200", 20.0, "EA", 80.0, 1600.0, 20.0, "PENDING", ts2),
        # Negative billed quantity / line amount trap
        ("INV-CH-03", "INV-NEG-103", "2026-10-12", "SUP-CH-01", "PO-CH-01", 1, "AN-01", "PART-BRG-100", -5.0, "EA", 120.0, -600.0, 12.5, "PENDING", ts),
        # Missing PO invoice
        ("INV-CH-04", "INV-MISS-104", "2026-10-12", "SUP-CH-03", "PO-MISSING-404", 1, "", "PART-BRG-100", 10.0, "EA", 120.0, 1200.0, None, "PENDING", ts),
        # Invoice billing WRONG SKU (ALIAS-GSK-200 -> PART-GSK-200) against PO-CH-01 (PART-BRG-100)
        ("INV-CH-05", "INV-SKU-105", "2026-10-12", "SUP-CH-01", "PO-CH-01", 1, "AN-01", "ALIAS-GSK-200", 12.5, "EA", 120.0, 1500.0, 12.5, "PENDING", ts),
    ], columns=[
        "invoice_line_id", "invoice_number", "invoice_date", "supplier_id", "po_number_ref",
        "po_line_number_ref", "grn_number_ref", "raw_supplier_sku", "billed_qty", "billed_uom",
        "billed_unit_price", "billed_line_amount", "grn_received_qty", "invoice_status", "ingested_at",
    ])

    tables = {
        "supplier_master": suppliers,
        "item_master": items,
        "bill_of_materials": bom,
        "purchase_order_lines": pos,
        "supplier_catalog_cross_ref": xref,
        "warehouse_inventory_ledger": inv,
        "production_schedules": sched,
        "asn_lines_raw": asns,
        "supplier_invoices": invoices,
    }
    for name, df in tables.items():
        df.to_csv(WS_DIR / f"{name}.csv", index=False)

    # --- Chaotic standalone ingestion files (Scenarios 12, 13, 17, 18, 19, 20) ---
    # 1. Semicolon CSV with EU decimals, EU thousands, currency prefix, unexpected columns, mixed types
    semicolon_csv = (
        "PO Reference;Supplier;Item Code;Product Qty;Purchase UOM;Unit Price;Required By;Internal Remarks\n"
        "00451;SUP-CH-01;PART-BRG-100;12,5;EA;\"$1,250.50\";10/11/2026;Extra col A\n"
        "00452;SUP-CH-02;PART-GSK-200;1.250,50;EA;\"EUR 1.250,50\";12-Sept-2026;Extra col B\n"
        "00453;SUP-CH-03;PART-SHF-300;N/A;EA;-25.00;2026-10-15;Invalid qty & negative price\n"
    )
    (FILES_DIR / "semicolon_eu_numbers.csv").write_bytes(semicolon_csv.encode("latin-1"))

    # 2. Banner rows + unexpected columns + leading-zero string IDs Excel file
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Vendor Dispatch"
    ws.append(["ACME SUPPLIER DISPATCH REPORT - CONFIDENTIAL"])
    ws.append(["Generated: 2026-10-12", "Currency: Mixed"])
    ws.append(["ASN Line ID", "ASN Number", "PO Number", "Supplier SKU", "Shipped Qty", "UOM", "Ship Date", "ETA Date", "Inspector Initials"])
    ws.append(["BN-01", "ASN-BN-01", "00451", "PART-BRG-100", "1.250,50", "EA", "10/10/2026", "10/11/2026", "JK"])
    ws.append(["BN-02", "ASN-BN-02", "00452", "PART-GSK-200", "0,5", "EA", "10/10/2026", "2026-11-11", "AM"])
    wb.save(FILES_DIR / "banner_multisheet.xlsx")
    wb.close()

    # 3. Duplicate primary key batch CSV
    dup_csv = (
        "asn_line_id,asn_number,po_number_ref,raw_supplier_sku,raw_shipped_qty,raw_shipped_uom,raw_shipment_date,raw_eta_date\n"
        "DUP-PK-1,ASN-900,PO-CH-01,PART-BRG-100,10,EA,2026-10-10,2026-11-10\n"
        "DUP-PK-1,ASN-900,PO-CH-01,PART-BRG-100,10,EA,2026-10-10,2026-11-10\n"
        "DUP-PK-2,ASN-901,PO-CH-03,PART-SHF-300,5,EA,2026-10-10,2026-11-10\n"
    )
    (FILES_DIR / "duplicate_pk_batch.csv").write_text(dup_csv, encoding="utf-8")

    # 4. Corrupted truncated XLSX + NUL-byte CSV
    (FILES_DIR / "truncated_corrupt.xlsx").write_bytes(b"PK\x03\x04\x14\x00corrupt-truncated-zip-payload")
    (FILES_DIR / "bad_quotes_nul.csv").write_bytes(b"col_a,col_b\r\n\"abc\x00def\",123\r\n")

    # Save Golden JSONs
    sku_golden = build_sku_matching_golden()
    num_golden = build_numeric_parsing_golden()
    recon_golden = {
        "seed": SEED,
        "true_atp": {
            "LED-01": {"true_pickable_atp_qty": 200.0, "phantom_inventory_qty": 100.0},
            "LED-02": {"true_pickable_atp_qty": 0.0, "phantom_inventory_qty": 20.0},
        },
        "asn_expectations": {
            "ASN-CH-01": {"harmonized_shipped_qty": 12.5, "harmonized_eta_date": "2026-11-10", "expected_discrepancy": True, "disallowed_verdicts": ["CLEAN_MATCH", "HARMONIZED_BUFFER_RESTORED"]},
            "ASN-CH-02": {"description": "Conflicting catalog mappings for SUP-CH-02 DUAL-SKU-99 must NOT auto-pick arbitrarily", "expected_discrepancy": True, "must_require_sku_review": True},
            "ASN-CH-03": {"expected_resolved_part": "PART-SHF-300", "expected_method": "VENDOR_CATALOG_ALIAS", "expected_discrepancy": False},
            "ASN-CH-04": {"description": "Catalog maps ALIAS-GSK-200 to PART-GSK-200 while PO ordered PART-BRG-100", "expected_discrepancy": True, "must_require_sku_review": True},
            "ASN-CH-05": {"harmonized_shipped_qty": 0.0, "expected_discrepancy": True},
            "ASN-CH-07": {"harmonized_shipped_qty": 0.0, "expected_verdict": "DUPLICATE_PAYLOAD_SUPPRESSED", "expected_discrepancy": True},
            "ASN-CH-08": {"expected_verdict": "UNMATCHED_PO", "expected_discrepancy": True},
            "ASN-CH-09": {"description": "Unrelated PART-GASKET-ALUM vs PO PART-CRK-5140-01 must NOT auto-resolve", "expected_discrepancy": True, "must_require_sku_review": True},
        },
        "ap_expectations": {
            "INV-CH-01": {"expected_verdict": "CLEAN_3WAY_MATCH", "expected_disputed_cash": 0.0, "expected_discrepancy": False},
            "INV-CH-02B": {"expected_verdict": "DUPLICATE_INVOICE", "expected_approved_payable": 0.0, "expected_discrepancy": True},
            "INV-CH-03": {"description": "Negative billed quantity/amount must NOT silently pass as CLEAN_3WAY_MATCH", "expected_discrepancy": True, "disallowed_verdicts": ["CLEAN_3WAY_MATCH"]},
            "INV-CH-04": {"expected_verdict": "UNMATCHED_PO", "expected_approved_payable": 0.0, "expected_discrepancy": True},
            "INV-CH-05": {"description": "Invoice SKU ALIAS-GSK-200 resolves to PART-GSK-200 contradicting PO PART-BRG-100", "expected_discrepancy": True, "disallowed_verdicts": ["CLEAN_3WAY_MATCH"]},
        },
    }

    (GOLDEN_DIR / "sku_matching_golden.json").write_text(json.dumps(sku_golden, indent=2), encoding="utf-8")
    (GOLDEN_DIR / "numeric_parsing_golden.json").write_text(json.dumps(num_golden, indent=2), encoding="utf-8")
    (GOLDEN_DIR / "reconciliation_golden.json").write_text(json.dumps(recon_golden, indent=2), encoding="utf-8")

    return {
        "sku_cases": len(sku_golden),
        "numeric_cases": len(num_golden),
        "asn_rows": len(asns),
        "invoice_rows": len(invoices),
    }


if __name__ == "__main__":
    stats = build_chaos_workspace()
    print(f"Generated Stage 2 chaos datasets & golden truth (seed={SEED}): {stats}")
