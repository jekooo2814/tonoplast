"""
Stage 2 Regression Tests — Supplier Data Chaos & Data Quality Testing.

Verifies deterministic chaos datasets (seed=20261220), SKU matching Precision/Recall/F1,
international numeric/currency separator parsing, conflicting supplier catalogues,
wrong-SKU/negative AP invoice guards, Excel banner row promotion, duplicate PK handling,
and corrupted upload HTTP error boundaries.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from tonoplast.api.server import create_app
from tonoplast.engine.client import TonoplastClient
from tonoplast.engine.harmonizer import (
    load_supplier_catalog_cross_ref,
    normalize_uom_quantity,
    parse_numeric_value,
    resolve_supplier_sku,
)
from tonoplast.ingestion.loader import load_tabular_file, validate_and_prepare_table

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / "qa"
WS_DIR = QA_DIR / "datasets" / "chaos_workspace"
FILES_DIR = QA_DIR / "datasets" / "ingestion_files"
GOLDEN_DIR = QA_DIR / "golden_results"

AUTO_RESOLVED_SKU_METHODS = {
    "EXACT_MATCH",
    "HYPHEN_NORMALIZED",
    "VENDOR_PREFIX_STRIPPED",
    "VENDOR_CATALOG_ALIAS",
    "PO_TOKEN_SIMILARITY",
    "JARO_WINKLER_FUZZY",
    "PO_LINEAGE_FALLBACK",
}


def test_s2_sku_matching_golden_precision_recall_f1() -> None:
    """BUG-010 regression: zero unsafe auto-resolutions (FP=0, FN=0) on Stage 2 golden suite."""
    cases = json.loads((GOLDEN_DIR / "sku_matching_golden.json").read_text(encoding="utf-8"))
    tp = fp = tn = fn = 0
    for c in cases:
        resolved, method, _ = resolve_supplier_sku(c["raw_sku"], c["po_sku"], catalog_map=c["catalog"])
        predicted_auto = method in AUTO_RESOLVED_SKU_METHODS
        if c["should_auto_resolve"]:
            if predicted_auto and resolved == c["expected_sku"]:
                tp += 1
            else:
                fn += 1
        else:
            if predicted_auto:
                fp += 1
            else:
                tn += 1

    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    assert fp == 0, f"Unsafe SKU auto-resolutions found: FP={fp}"
    assert fn == 0, f"Missed valid SKU matches: FN={fn}"
    assert precision == 1.0
    assert recall == 1.0


def test_s2_international_numeric_and_currency_parsing() -> None:
    """BUG-009 regression: EU comma decimals, multi-dot/Indian/space thousands, currencies."""
    cases = json.loads((GOLDEN_DIR / "numeric_parsing_golden.json").read_text(encoding="utf-8"))
    for c in cases:
        parsed = parse_numeric_value(c["raw"])
        if c["valid"]:
            assert parsed == pytest.approx(float(c["expected"]), abs=1e-6), f"{c['id']}: {c['raw']}"
        else:
            assert parsed is None, f"{c['id']}: expected None for {c['raw']!r}, got {parsed}"

    assert normalize_uom_quantity("12,5", "EA", "EA") == 12.5
    assert normalize_uom_quantity("1.250,50", "EA", "EA") == 1250.5


def test_s2_chaos_ingestion_files_semicolon_banner_duplicate_pk_and_corrupt(tmp_path: Path) -> None:
    """BUG-009 & BUG-013 regression: Latin-1 semicolon EU CSV, banner XLSX, dup PKs, corrupt XLSX."""
    semi_df = load_tabular_file(FILES_DIR / "semicolon_eu_numbers.csv")
    semi_rep = validate_and_prepare_table(semi_df, "PURCHASE_ORDER_LINES")
    assert semi_rep.is_valid
    assert semi_rep.rows_loaded == 3
    assert list(semi_rep.dataframe["ordered_qty"]) == [12.5, 1250.5, 0.0]
    assert list(semi_rep.dataframe["unit_price"]) == [1250.5, 1250.5, -25.0]
    assert str(semi_rep.dataframe["po_number"].iloc[0]) == "00451"
    assert any("ordered_qty" in w and ("non-numeric" in w.lower() or "empty/na" in w.lower()) for w in semi_rep.warnings)
    assert any("negative numeric" in w.lower() for w in semi_rep.warnings)

    banner_df = load_tabular_file(FILES_DIR / "banner_multisheet.xlsx")
    banner_rep = validate_and_prepare_table(banner_df, "ASN_LINES_RAW")
    assert banner_rep.is_valid
    assert banner_rep.rows_loaded == 2
    assert list(banner_rep.dataframe["raw_shipped_qty"]) == [1250.5, 0.5]
    assert list(banner_rep.dataframe["po_number_ref"]) == ["00451", "00452"]

    app = create_app(data_dir=tmp_path / "api_ws", db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(app) as tc:
        # Duplicate PK batch ingests cleanly with warning instead of crashing with 500
        dup_bytes = (FILES_DIR / "duplicate_pk_batch.csv").read_bytes()
        resp_dup = tc.post(
            "/api/v1/ingest/ASN_LINES_RAW",
            files={"file": ("duplicate_pk_batch.csv", dup_bytes, "text/csv")},
        )
        assert resp_dup.status_code == 200
        payload_dup = resp_dup.json()
        assert payload_dup["rows_loaded"] == 2
        assert any("duplicate primary key" in w.lower() for w in payload_dup["warnings"])

        # Corrupted truncated XLSX returns clean HTTP 422, not unhandled 500
        corrupt_bytes = (FILES_DIR / "truncated_corrupt.xlsx").read_bytes()
        resp_corrupt = tc.post(
            "/api/v1/ingest/ASN_LINES_RAW",
            files={"file": ("truncated_corrupt.xlsx", corrupt_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert resp_corrupt.status_code == 422

        # NUL bytes sanitized cleanly
        nul_df = load_tabular_file(FILES_DIR / "bad_quotes_nul.csv")
        assert len(nul_df) == 1


def test_s2_conflicting_catalogs_precedence_and_ap_guards() -> None:
    """BUG-011 & BUG-012 regression: supplier-specific vs GLOBAL precedence, conflicting catalogs, AP negative/SKU checks."""
    # Helper map drops conflicting aliases rather than picking arbitrarily
    conflict_df = load_tabular_file(WS_DIR / "supplier_catalog_cross_ref.csv")
    helper_map = load_supplier_catalog_cross_ref(conflict_df)
    assert "DUALSKU99" not in helper_map
    assert "SPECX1" not in helper_map
    assert helper_map.get("ALIASGSK200") == "PART-GSK-200"

    golden = json.loads((GOLDEN_DIR / "reconciliation_golden.json").read_text(encoding="utf-8"))
    client = TonoplastClient(db_path=":memory:", data_dir=WS_DIR, demo_mode=False)
    try:
        res = client.compute_analytical_marts()
        triage_by_id = {r["asn_line_id"]: r for _, r in res["triage_queue"].iterrows()}
        lineage_by_id = {r["asn_line_id"]: r for _, r in res["asn_lineage_mart"].iterrows()}
        ap_by_id = {r["invoice_line_id"]: r for _, r in res["ap_reconciliation_mart"].iterrows()}
        atp_by_id = {r["ledger_id"]: r for _, r in res["inventory_mart"].iterrows()}

        # True ATP clamps negative physical stock to 0.0
        for lid, exp in golden["true_atp"].items():
            assert float(atp_by_id[lid]["true_pickable_atp_qty"]) == pytest.approx(exp["true_pickable_atp_qty"])

        # Supplier-specific catalog beats GLOBAL despite alphabetical order
        assert lineage_by_id["ASN-CH-03"]["resolved_part_num"] == "PART-SHF-300"
        assert lineage_by_id["ASN-CH-03"]["sku_match_method"] == "VENDOR_CATALOG_ALIAS"

        # Conflicting catalog, catalog-PO SKU mismatch, and same-family unrelated prefix all quarantine cleanly
        for bad_asn in ("ASN-CH-02", "ASN-CH-04", "ASN-CH-09"):
            assert bad_asn in triage_by_id
            assert triage_by_id[bad_asn]["operational_verdict"] == "SKU_REVIEW_REQUIRED"

        assert lineage_by_id["ASN-CH-05"]["harmonized_shipped_qty"] == 0.0
        assert triage_by_id["ASN-CH-07"]["operational_verdict"] == "DUPLICATE_PAYLOAD_SUPPRESSED"
        assert triage_by_id["ASN-CH-08"]["operational_verdict"] == "UNMATCHED_PO"

        # AP 3-way checks: supplier-specific clean match, duplicate, negative, missing PO, wrong SKU
        assert ap_by_id["INV-CH-01"]["ap_verdict"] == "CLEAN_3WAY_MATCH"
        assert ap_by_id["INV-CH-01"]["internal_part_num"] == "PART-SHF-300"
        assert ap_by_id["INV-CH-02B"]["ap_verdict"] == "DUPLICATE_INVOICE"
        assert ap_by_id["INV-CH-03"]["ap_verdict"] == "INVALID_NEGATIVE_INVOICE"
        assert float(ap_by_id["INV-CH-03"]["approved_payable_amount"]) == 0.0
        assert float(ap_by_id["INV-CH-03"]["disputed_cash_amount"]) == 600.0
        assert ap_by_id["INV-CH-04"]["ap_verdict"] == "UNMATCHED_PO"
        assert ap_by_id["INV-CH-05"]["ap_verdict"] == "SKU_MISMATCH"
        assert float(ap_by_id["INV-CH-05"]["approved_payable_amount"]) == 0.0
        assert float(ap_by_id["INV-CH-05"]["disputed_cash_amount"]) == 1500.0
    finally:
        client.close()
