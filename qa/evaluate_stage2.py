"""
Stage 2 Chaos & Data Quality Metrics Evaluator.
Computes SKU Matching Precision/Recall/F1, Numeric/Ingestion Data Quality,
and Reconciliation discrepancy detection accuracy against qa/golden_results/.
"""

from __future__ import annotations

import json
import math
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from tonoplast.engine.client import TonoplastClient
from tonoplast.engine.harmonizer import normalize_uom_quantity, parse_numeric_value, resolve_supplier_sku
from tonoplast.ingestion.loader import _coerce_numeric_series, load_tabular_file, validate_and_prepare_table

ROOT = Path(__file__).resolve().parent
WS_DIR = ROOT / "datasets" / "chaos_workspace"
FILES_DIR = ROOT / "datasets" / "ingestion_files"
GOLDEN_DIR = ROOT / "golden_results"

AUTO_RESOLVED_SKU_METHODS = {
    "EXACT_MATCH",
    "HYPHEN_NORMALIZED",
    "VENDOR_PREFIX_STRIPPED",
    "VENDOR_CATALOG_ALIAS",
    "PO_TOKEN_SIMILARITY",
    "JARO_WINKLER_FUZZY",
    "PO_LINEAGE_FALLBACK",
}


def evaluate_sku_matching() -> Dict[str, Any]:
    cases = json.loads((GOLDEN_DIR / "sku_matching_golden.json").read_text(encoding="utf-8"))
    tp = fp = tn = fn = 0
    false_positives: List[Dict[str, Any]] = []
    false_negatives: List[Dict[str, Any]] = []

    for c in cases:
        resolved, method, conf = resolve_supplier_sku(
            c["raw_sku"],
            c["po_sku"],
            catalog_map=c["catalog"],
        )
        predicted_auto = method in AUTO_RESOLVED_SKU_METHODS
        should_auto = bool(c["should_auto_resolve"])

        if should_auto:
            if predicted_auto and resolved == c["expected_sku"]:
                tp += 1
            else:
                fn += 1
                false_negatives.append({**c, "actual_sku": resolved, "actual_method": method, "actual_conf": conf})
        else:
            if predicted_auto:
                fp += 1
                false_positives.append({**c, "actual_sku": resolved, "actual_method": method, "actual_conf": conf})
            else:
                tn += 1

    precision = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
    f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) else 0.0
    return {
        "total": len(cases),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


def evaluate_numeric_and_ingestion_quality() -> Dict[str, Any]:
    cases = json.loads((GOLDEN_DIR / "numeric_parsing_golden.json").read_text(encoding="utf-8"))
    num_matches = 0
    num_mismatches: List[Dict[str, Any]] = []
    for c in cases:
        if c["valid"]:
            parsed = float(_coerce_numeric_series(pd.Series([c["raw"]]), default=math.nan).iloc[0])
            direct_parsed = parse_numeric_value(c["raw"])
            exp_val = float(c["expected"])
            uom_ok = True
            if exp_val >= 0:
                uom_parsed = normalize_uom_quantity(c["raw"], "EA", "EA")
                uom_ok = abs(uom_parsed - round(exp_val, 2)) < 1e-4
            ok = (
                math.isfinite(parsed)
                and direct_parsed is not None
                and abs(parsed - exp_val) < 1e-6
                and abs(direct_parsed - exp_val) < 1e-6
                and uom_ok
            )
            if ok:
                num_matches += 1
            else:
                num_mismatches.append({
                    **c,
                    "loader_parsed": None if math.isnan(parsed) else parsed,
                    "direct_parsed": direct_parsed,
                })
        else:
            parsed = float(_coerce_numeric_series(pd.Series([c["raw"]]), default=-999999.0).iloc[0])
            direct_parsed = parse_numeric_value(c["raw"])
            if parsed == -999999.0 and direct_parsed is None:
                num_matches += 1
            else:
                num_mismatches.append({**c, "loader_parsed": parsed, "direct_parsed": direct_parsed})

    # File ingestion tests: semicolon EU CSV, banner XLSX, duplicate PK CSV, truncated corrupt XLSX, NUL-byte CSV
    file_checks: Dict[str, Any] = {}

    semi_df = load_tabular_file(FILES_DIR / "semicolon_eu_numbers.csv")
    semi_rep = validate_and_prepare_table(semi_df, "PURCHASE_ORDER_LINES")
    file_checks["semicolon_eu_rows"] = semi_rep.rows_loaded
    file_checks["semicolon_eu_qty_row0"] = float(semi_rep.dataframe["ordered_qty"].iloc[0]) if semi_rep.rows_loaded else None
    file_checks["semicolon_eu_qty_row1"] = float(semi_rep.dataframe["ordered_qty"].iloc[1]) if semi_rep.rows_loaded > 1 else None
    file_checks["semicolon_eu_price_row0"] = float(semi_rep.dataframe["unit_price"].iloc[0]) if semi_rep.rows_loaded else None
    file_checks["semicolon_eu_po_leading_zero"] = str(semi_rep.dataframe["po_number"].iloc[0]) if semi_rep.rows_loaded else None
    file_checks["semicolon_eu_invalid_qty_warning"] = any("ordered_qty" in w or "numeric" in w.lower() or "negative" in w.lower() for w in semi_rep.warnings)

    banner_df = load_tabular_file(FILES_DIR / "banner_multisheet.xlsx")
    banner_rep = validate_and_prepare_table(banner_df, "ASN_LINES_RAW")
    file_checks["banner_xlsx_rows"] = banner_rep.rows_loaded
    file_checks["banner_xlsx_missing_required"] = banner_rep.missing_required

    dup_df = load_tabular_file(FILES_DIR / "duplicate_pk_batch.csv")
    dup_rep = validate_and_prepare_table(dup_df, "ASN_LINES_RAW")
    with tempfile.TemporaryDirectory() as tmpdir:
        client_dup = TonoplastClient(db_path=":memory:", data_dir=Path(tmpdir), demo_mode=False)
        try:
            client_dup.bootstrap_schema_and_data()
            loaded_dup = client_dup.ingest_table("ASN_LINES_RAW", dup_rep.dataframe, persist_csv=False)
            file_checks["duplicate_pk_ingest_ok"] = True
            file_checks["duplicate_pk_rows_after_dedupe"] = loaded_dup
        except Exception as exc:
            file_checks["duplicate_pk_ingest_ok"] = False
            file_checks["duplicate_pk_error"] = f"{type(exc).__name__}: {exc}"
        finally:
            client_dup.close()

    for bad_name in ("truncated_corrupt.xlsx", "bad_quotes_nul.csv"):
        try:
            bad_df = load_tabular_file(FILES_DIR / bad_name)
            file_checks[bad_name] = f"loaded_{len(bad_df)}_rows"
        except Exception as exc:
            file_checks[bad_name] = f"raised_{type(exc).__name__}"

    return {
        "numeric_accuracy": f"{num_matches}/{len(cases)}",
        "numeric_accuracy_pct": round(100.0 * num_matches / len(cases), 2),
        "numeric_mismatches": num_mismatches,
        "file_checks": file_checks,
    }


def evaluate_reconciliation() -> Dict[str, Any]:
    golden = json.loads((GOLDEN_DIR / "reconciliation_golden.json").read_text(encoding="utf-8"))
    client = TonoplastClient(db_path=":memory:", data_dir=WS_DIR, demo_mode=False)
    try:
        res = client.compute_analytical_marts()
        atp_df = res["inventory_mart"]
        triage_df = res["triage_queue"]
        ap_df = res["ap_reconciliation_mart"]
        lineage_df = res["asn_lineage_mart"]

        correct_detections = 0
        missed_discrepancies: List[str] = []
        false_alerts: List[str] = []
        incorrect_auto_resolutions: List[str] = []

        # True ATP check
        atp_by_id = {r["ledger_id"]: r for _, r in atp_df.iterrows()}
        for lid, exp in golden["true_atp"].items():
            row = atp_by_id.get(lid)
            if row is not None and abs(float(row["true_pickable_atp_qty"]) - exp["true_pickable_atp_qty"]) < 1e-3:
                correct_detections += 1
            else:
                missed_discrepancies.append(f"ATP:{lid} actual={row['true_pickable_atp_qty'] if row is not None else None}")

        # ASN Triage check
        asn_by_id = {r["asn_line_id"]: r for _, r in triage_df.iterrows()}
        lin_by_id = {r["asn_line_id"]: r for _, r in lineage_df.iterrows()}

        for aid, exp in golden["asn_expectations"].items():
            row = asn_by_id.get(aid)
            if row is None:
                row = lin_by_id.get(aid)
            if row is None:
                missed_discrepancies.append(f"ASN:{aid}:missing")
                continue
            verdict = row.get("operational_verdict")
            method = row.get("sku_match_method")
            resolved = row.get("resolved_part_num")
            if exp.get("must_require_sku_review"):
                # Must be flagged in triage AND verdict must indicate SKU review (not clean/buffer/wrong resolution)
                if aid in asn_by_id and verdict == "SKU_REVIEW_REQUIRED":
                    correct_detections += 1
                else:
                    incorrect_auto_resolutions.append(
                        f"ASN:{aid}: resolved={resolved} method={method} verdict={verdict}"
                    )
            elif "expected_resolved_part" in exp:
                if resolved == exp["expected_resolved_part"] and method == exp["expected_method"]:
                    correct_detections += 1
                else:
                    incorrect_auto_resolutions.append(
                        f"ASN:{aid}: expected={exp['expected_resolved_part']} actual={resolved} method={method} verdict={verdict}"
                    )
            elif "expected_verdict" in exp:
                if verdict == exp["expected_verdict"]:
                    correct_detections += 1
                else:
                    missed_discrepancies.append(f"ASN:{aid}: expected={exp['expected_verdict']} actual={verdict}")
            elif "harmonized_shipped_qty" in exp:
                qty_ok = abs(float(row["harmonized_shipped_qty"]) - float(exp["harmonized_shipped_qty"])) < 1e-3
                verdict_ok = verdict not in exp.get("disallowed_verdicts", [])
                if qty_ok and verdict_ok:
                    correct_detections += 1
                else:
                    missed_discrepancies.append(
                        f"ASN:{aid}: qty={row['harmonized_shipped_qty']} verdict={verdict}"
                    )

        # AP 3-Way check
        ap_by_id = {r["invoice_line_id"]: r for _, r in ap_df.iterrows()}
        for iid, exp in golden["ap_expectations"].items():
            row = ap_by_id.get(iid)
            if row is None:
                missed_discrepancies.append(f"AP:{iid}:missing")
                continue
            verdict = row["ap_verdict"]
            if "expected_verdict" in exp:
                if verdict == exp["expected_verdict"]:
                    correct_detections += 1
                elif not exp["expected_discrepancy"]:
                    false_alerts.append(f"AP:{iid}: actual={verdict}")
                else:
                    missed_discrepancies.append(f"AP:{iid}: expected={exp['expected_verdict']} actual={verdict}")
            elif "disallowed_verdicts" in exp:
                if verdict not in exp["disallowed_verdicts"]:
                    correct_detections += 1
                else:
                    missed_discrepancies.append(f"AP:{iid}: unsafe verdict={verdict} (disputed={row['disputed_cash_amount']}, approved={row['approved_payable_amount']})")

        return {
            "correct_detections": correct_detections,
            "missed_discrepancies": missed_discrepancies,
            "false_alerts": false_alerts,
            "incorrect_auto_resolutions": incorrect_auto_resolutions,
        }
    finally:
        client.close()


def compute_six_dq_dimensions() -> Dict[str, Any]:
    """Computes the 6 Stage 2 Data Quality dimensions across the deterministic chaos workspace."""
    suppliers = pd.read_csv(WS_DIR / "supplier_master.csv", dtype=str, keep_default_na=False)
    items = pd.read_csv(WS_DIR / "item_master.csv", dtype=str, keep_default_na=False)
    pos = pd.read_csv(WS_DIR / "purchase_order_lines.csv", dtype=str, keep_default_na=False)
    asns = pd.read_csv(WS_DIR / "asn_lines_raw.csv", dtype=str, keep_default_na=False)
    invs = pd.read_csv(WS_DIR / "supplier_invoices.csv", dtype=str, keep_default_na=False)
    xref = pd.read_csv(WS_DIR / "supplier_catalog_cross_ref.csv", dtype=str, keep_default_na=False)

    # 1. Completeness: non-empty mandatory fields across chaos ASN + Invoice feeds
    req_asn = [c for c in ("asn_line_id", "po_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_eta_date") if c in asns.columns]
    req_inv = [c for c in ("invoice_line_id", "po_number_ref", "raw_supplier_sku", "billed_qty") if c in invs.columns]
    non_empty = int(sum((asns[c].str.strip() != "").sum() for c in req_asn) + sum((invs[c].str.strip() != "").sum() for c in req_inv))
    total_req = len(asns) * len(req_asn) + len(invs) * len(req_inv)

    # 2. Validity: valid non-negative quantities & valid ETAs in raw feeds
    valid_asn_rows = sum(
        (parse_numeric_value(r["raw_shipped_qty"]) or -1.0) >= 0.0 and pd.notna(pd.to_datetime(r["raw_eta_date"], errors="coerce", dayfirst=True))
        for _, r in asns.iterrows()
    )
    valid_inv_rows = sum(
        (parse_numeric_value(r["billed_qty"]) or -1.0) >= 0.0 and (parse_numeric_value(r["billed_unit_price"]) or -1.0) >= 0.0
        for _, r in invs.iterrows()
    )

    # 3. Uniqueness: primary-key + business-key duplicate checks (e.g. AN-DUP, INV-DUP-102)
    dup_asn_numbers = int(asns["asn_number"].duplicated().sum())
    dup_inv_numbers = int(invs["invoice_number"].duplicated().sum())

    # 4. Consistency: conflicting catalog keys detected in SUPPLIER_CATALOG_CROSS_REF
    conflicting_xref = int(xref.groupby(["supplier_id", "clean_supplier_part_num"])["internal_part_num"].nunique().gt(1).sum())

    # 5. Referential integrity: valid supplier_id & valid po_number_ref FK hits
    sup_ids = set(suppliers["supplier_id"])
    po_nums = set(pos["po_number"])
    item_nums = set(items["internal_part_num"])
    asn_fk_ok = sum(r["supplier_id"] in sup_ids and r["po_number_ref"] in po_nums for _, r in asns.iterrows())
    inv_fk_ok = sum(r["supplier_id"] in sup_ids and r["po_number_ref"] in po_nums for _, r in invs.iterrows())

    return {
        "completeness_ratio": round(non_empty / total_req, 4),
        "raw_validity_ratio": round((valid_asn_rows + valid_inv_rows) / (len(asns) + len(invs)), 4),
        "injected_business_duplicates": {"asn_duplicates": dup_asn_numbers, "invoice_duplicates": dup_inv_numbers},
        "catalog_conflicts_present": conflicting_xref,
        "referential_integrity_ratio": round((asn_fk_ok + inv_fk_ok) / (len(asns) + len(invs)), 4),
        "master_item_count": len(item_nums),
    }


if __name__ == "__main__":
    print("=== SKU MATCHING ===")
    print(json.dumps(evaluate_sku_matching(), indent=2))
    print("\n=== NUMERIC & INGESTION QUALITY ===")
    print(json.dumps(evaluate_numeric_and_ingestion_quality(), indent=2))
    print("\n=== DATA QUALITY DIMENSIONS (CHAOS FEED) ===")
    print(json.dumps(compute_six_dq_dimensions(), indent=2))
    print("\n=== RECONCILIATION ===")
    print(json.dumps(evaluate_reconciliation(), indent=2))
