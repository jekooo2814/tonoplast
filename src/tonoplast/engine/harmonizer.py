"""
harmonizer.py
Core SKU, UOM, and multi-format date harmonization algorithms plus DuckDB UDF bindings.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import math
from pathlib import Path
import re
from typing import Any, Dict, Set, Tuple

import yaml

from tonoplast.engine.paths import resolve_rules_dir
from tonoplast.engine.rule_schema import RulePack

_DIGITS_RE = re.compile(r"\d+")
_NON_ALNUM_RE = re.compile(r"[^A-Z0-9]")
_REV_PATTERN_RE = re.compile(r"^(.*?)(?:[-_]?(?:REV|R)?)(\d{1,3}|[A-Z]{1,2})$")
_SPLIT_TOKEN_RE = re.compile(r"[-_./\s]")


def load_supplier_catalog_cross_ref(
    source: str | Path | Any = None,
) -> Dict[str, str]:
    """
    Loads supplier-to-internal part cross-references from an explicit DataFrame or CSV path.
    Returns a dictionary mapping clean_supplier_part_num -> internal_part_num.
    """
    if source is None:
        return {}
    try:
        import pandas as pd

        if isinstance(source, pd.DataFrame):
            df = source
        else:
            path = Path(source)
            df = pd.read_csv(path) if path.exists() else None
    except Exception:
        df = None

    if df is not None and len(df) > 0:
        if "is_active" in df.columns:
            active_mask = [
                bool(v) if isinstance(v, bool) else str(v).strip().lower() in {"true", "1", "yes", "y", "active"}
                for v in df["is_active"].tolist()
            ]
            active = df[active_mask]
        else:
            active = df
        mapping: Dict[str, str] = {}
        conflicted: Set[str] = set()
        for _, row in active.iterrows():
            raw_k = str(row.get("clean_supplier_part_num", row.get("supplier_part_num", ""))).strip().upper()
            clean_k = re.sub(r"[^A-Z0-9]", "", raw_k)
            internal_v = str(row.get("internal_part_num", "")).strip().upper()
            if clean_k and internal_v:
                if clean_k in mapping and mapping[clean_k] != internal_v:
                    conflicted.add(clean_k)
                else:
                    mapping[clean_k] = internal_v
        for bad_k in conflicted:
            mapping.pop(bad_k, None)
        return mapping

    return {}


KNOWN_SUPPLIER_SKU_ALIASES: Dict[str, str] = {}


def extract_adaptive_ngrams(s: str) -> Set[str]:
    """
    Extracts boundary-padded character n-grams for fast candidate pre-filtering:
    - Short strings (<= 4 chars): pads '^...$' and extracts bigrams (2-grams).
    - Longer strings (> 4 chars): extracts trigrams (3-grams) plus boundary bigrams.
    """
    cleaned = (s or "").strip().upper()
    if not cleaned:
        return set()

    length = len(cleaned)
    ngrams: Set[str] = set()
    padded = f"^{cleaned}$"
    ngrams.add(padded[:2])
    ngrams.add(padded[-2:])

    if length <= 4:
        for i in range(len(padded) - 1):
            ngrams.add(padded[i : i + 2])
    else:
        for i in range(length - 2):
            ngrams.add(cleaned[i : i + 3])

    return ngrams


def build_ngram_inverted_index(catalog: Dict[str, str]) -> Dict[str, Set[str]]:
    """Constructs an in-memory inverted index mapping n-grams to catalog alias keys."""
    index: Dict[str, Set[str]] = {}
    for alias_key in catalog:
        for ng in extract_adaptive_ngrams(alias_key):
            index.setdefault(ng, set()).add(alias_key)
    return index


_ALIAS_NGRAM_INDEX: Dict[str, Set[str]] = build_ngram_inverted_index(KNOWN_SUPPLIER_SKU_ALIASES)


def _load_bundled_engine_rules() -> Tuple[Dict[str, str], Dict[str, Dict[str, str]]]:
    """Load bundled UOM synonyms and mismatch reason-code taxonomies from YAML rule packs."""
    uoms: Dict[str, str] = {}
    reasons: Dict[str, Dict[str, str]] = {}
    rules_dir = resolve_rules_dir()
    if not rules_dir.is_dir():
        return uoms, reasons
    for path in sorted([*rules_dir.glob("*.yml"), *rules_dir.glob("*.yaml")]):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not data.get("uom_synonyms") and not data.get("reason_codes"):
            continue
        pack = RulePack.model_validate(
            {
                "version": data.get("version", 1),
                "name": data.get("name", path.stem),
                "uom_synonyms": data.get("uom_synonyms", {}),
                "reason_codes": data.get("reason_codes", {}),
            }
        )
        for raw, target in pack.uom_synonyms.items():
            uoms.setdefault(raw, target)
        for code, spec in pack.reason_codes.items():
            reasons.setdefault(code, spec.model_dump())
    return uoms, reasons


# Populated at import time from src/tonoplast/rules/ (10_uom_synonyms.yml, 20_reason_codes.yml);
# canonical tokens (CASE, CTN, PKT, ...) need no entry because normalize_uom_quantity falls back directly.
UOM_SYNONYM_MAP, REASON_CODE_TAXONOMY = _load_bundled_engine_rules()


_CURRENCY_PREFIX_RE = re.compile(
    r"^(?:USD|INR|EUR|GBP|JPY|CAD|AUD|CHF|CNY|SGD|AED|RS\.?|[$₹€£¥])\s*",
    flags=re.IGNORECASE,
)
_CURRENCY_SUFFIX_RE = re.compile(
    r"\s*(?:USD|INR|EUR|GBP|JPY|CAD|AUD|CHF|CNY|SGD|AED|[$₹€£¥])$",
    flags=re.IGNORECASE,
)


def parse_numeric_value(raw_val: Any) -> float | None:
    """
    Parses international numeric strings with US, Indian, or European decimal/thousand
    separators, spaces/apostrophes, and currency symbols. Returns None on unparseable inputs.
    """
    if raw_val is None or isinstance(raw_val, bool):
        return None
    if isinstance(raw_val, int):
        return float(raw_val)
    if isinstance(raw_val, float):
        return None if (math.isnan(raw_val) or math.isinf(raw_val)) else float(raw_val)

    text = str(raw_val).replace("\u00a0", " ").replace("\x00", "").strip()
    if not text or text.lower() in {"nan", "none", "nat", "null", "na", "n/a"}:
        return None

    sign = ""
    if text[0] in "+-":
        sign = text[0]
        text = text[1:].strip()
    text = _CURRENCY_PREFIX_RE.sub("", text).strip()
    text = _CURRENCY_SUFFIX_RE.sub("", text).strip()
    if not text:
        return None
    if not sign and text[0] in "+-":
        sign = text[0]
        text = text[1:].strip()

    # Remove space or apostrophe grouping separators inside numeric tokens
    compact = re.sub(r"(?<=\d)[\s'](?=\d)", "", text)
    if not re.fullmatch(r"(?:\d+(?:[.,]\d+)*|[.,]\d+)", compact):
        return None

    comma_cnt = compact.count(",")
    dot_cnt = compact.count(".")

    if comma_cnt > 0 and dot_cnt > 0:
        last_comma = compact.rfind(",")
        last_dot = compact.rfind(".")
        if last_comma > last_dot:
            # European format e.g. 1.250,50 or 1.250.000,75
            if comma_cnt > 1:
                return None
            normalized = compact.replace(".", "").replace(",", ".")
        else:
            # US / Indian format e.g. 1,250.50 or 1,25,000.50
            if dot_cnt > 1:
                return None
            normalized = compact.replace(",", "")
    elif dot_cnt > 1:
        # Multi-dot thousands grouping e.g. 1.250.000
        if not re.fullmatch(r"\d{1,3}(?:\.\d{3})+", compact):
            return None
        normalized = compact.replace(".", "")
    elif comma_cnt > 1:
        # Multi-comma thousands grouping e.g. 1,250,000 or Indian 1,25,000
        if not re.fullmatch(r"\d{1,3}(?:,\d{2,3})*,\d{3}", compact):
            return None
        normalized = compact.replace(",", "")
    elif comma_cnt == 1:
        lhs, rhs = compact.split(",", 1)
        if not rhs:
            return None
        if lhs == "":
            normalized = f"0.{rhs}"
        elif lhs == "0" or len(rhs) != 3 or len(lhs) > 3:
            normalized = f"{lhs}.{rhs}"
        else:
            normalized = f"{lhs}{rhs}"
    else:
        normalized = compact

    try:
        val = float(f"{sign}{normalized}")
        return None if (math.isnan(val) or math.isinf(val)) else val
    except ValueError:
        return None


def normalize_uom_quantity(
    raw_qty: float | str | None,
    raw_uom: str | None,
    target_uom: str | None,
    pack_size_ea: float | None = 1.0,
    unit_weight_kg: float | None = 1.0,
) -> float:
    """
    Converts heterogeneous supplier dispatch quantities (BOX_100, PK_50, CASE_24, PKT_12, CTN_50, MT, LB, GMS, DZN, GROSS, PAIR)
    into the canonical ITEM_MASTER base_uom (EA, KG, LTR, MTR).
    """
    qty = parse_numeric_value(raw_qty)
    if qty is None or qty < 0.0:
        return 0.0

    src = (raw_uom or "").strip().upper()
    tgt = (target_uom or "EA").strip().upper()
    ea_synonyms = {"EA", "EACH", "PCS", "PIECES", "NOS", "UNITS", "NO"}

    # Delimiter is optional so delimiterless forms (e.g. CS100, PKT12) also match.
    pack_match = re.match(
        r"^(?:CASES|CARTONS|PACKETS|BOXES|CRATES|PACKS|BAGS|PALLETS|"
        r"CTNS|PKTS|PKGS|PKS|CASE|CARTON|PACKET|PALLET|"
        r"BOX|BAG|CRATE|PACK|CTN|PKT|PKG|PLT|CS|BX|PK)[_\s\-/]*(\d+)$",
        src,
    )
    if pack_match and (tgt in ea_synonyms or UOM_SYNONYM_MAP.get(tgt) in ea_synonyms):
        return round(qty * float(pack_match.group(1)), 2)
    if pack_match and UOM_SYNONYM_MAP.get(tgt, tgt) == "KG":
        if unit_weight_kg and unit_weight_kg > 0:
            return round(qty * float(pack_match.group(1)) * float(unit_weight_kg), 2)
        return 0.0

    tgt_canon = UOM_SYNONYM_MAP.get(tgt, tgt)
    if src in {"DZN", "DOZ", "DOZEN"} and tgt_canon in ea_synonyms:
        return round(qty * 12.0, 2)
    if src in {"GROSS", "GRS"} and tgt_canon in ea_synonyms:
        return round(qty * 144.0, 2)
    if src in {"PAIR", "PR", "PRS", "PAIRS"} and tgt_canon in ea_synonyms:
        return round(qty * 2.0, 2)
    if src in {"THOUSAND", "TH"} and tgt_canon in ea_synonyms:
        return round(qty * 1000.0, 2)

    src = UOM_SYNONYM_MAP.get(src, src)
    tgt = tgt_canon

    if src in ea_synonyms and tgt in ea_synonyms:
        return round(qty, 2)
    if src == tgt:
        return round(qty, 2)

    # pack_size_ea defaults to 1.0 meaning "unknown": both bare-pack branches
    # below treat <= 1.0 as unknown and fall back to 100.0 (see -> KG branch).
    if src in {"BOX", "BAG", "CRATE", "PACK", "PK", "PALLET", "CASE", "CTN", "PKT"} and tgt in ea_synonyms:
        multiplier = float(pack_size_ea) if pack_size_ea and pack_size_ea > 1.0 else 100.0
        return round(qty * multiplier, 2)

    if src in {"MT", "TON", "TONNE", "TONNES"} and tgt == "KG":
        return round(qty * 1000.0, 2)
    if src == "KG" and tgt in {"MT", "TON", "TONNE"}:
        return round(qty / 1000.0, 3)

    if src in {"G", "GM", "GRAM", "GRAMS"} and tgt == "KG":
        return round(qty / 1000.0, 3)
    if src == "KG" and tgt in {"G", "GM", "GRAM", "GRAMS"}:
        return round(qty * 1000.0, 2)

    if src in {"MT", "TON", "TONNE"} and tgt in ea_synonyms:
        return round((qty * 1000.0) / float(unit_weight_kg), 2) if unit_weight_kg and unit_weight_kg > 0 else 0.0
    if src == "KG" and tgt in ea_synonyms:
        return round(qty / float(unit_weight_kg), 2) if unit_weight_kg and unit_weight_kg > 0 else 0.0
    if src in ea_synonyms and tgt == "KG":
        return round(qty * float(unit_weight_kg), 2) if unit_weight_kg and unit_weight_kg > 0 else 0.0

    if src in {"LB", "LBS", "POUND", "POUNDS"} and tgt == "KG":
        return round(qty * 0.45359237, 2)

    if src in {"LTR", "L", "LITER", "LITRE"} and tgt in {"ML", "MILLILITER"}:
        return round(qty * 1000.0, 2)
    if src in {"ML", "MILLILITER"} and tgt in {"LTR", "L", "LITER", "LITRE"}:
        return round(qty / 1000.0, 3)

    if src in {"MTR", "M", "METER"} and tgt in {"MM", "MILLIMETER"}:
        return round(qty * 1000.0, 2)
    if src in {"MM", "MILLIMETER"} and tgt in {"MTR", "M", "METER"}:
        return round(qty / 1000.0, 3)

    if src in {"BOX", "BAG", "CRATE", "PACK", "PK", "PALLET", "CASE", "CTN", "PKT"} and tgt == "KG":
        if unit_weight_kg and unit_weight_kg > 0:
            # Align with the -> EA branch: default pack_size_ea=1.0 is "unknown" -> 100.0.
            effective_pack = float(pack_size_ea) if pack_size_ea and pack_size_ea > 1.0 else 100.0
            return round(qty * effective_pack * float(unit_weight_kg), 2)
        return 0.0

    return round(qty, 2)


def jaro_winkler_similarity(s1: str, s2: str, prefix_weight: float = 0.1) -> float:
    """Computes standard Jaro-Winkler string similarity in [0.0, 1.0]."""
    a = (s1 or "").strip().upper()
    b = (s2 or "").strip().upper()
    if a == b:
        return 1.0 if a else 0.0
    len_a, len_b = len(a), len(b)
    if len_a == 0 or len_b == 0:
        return 0.0

    match_dist = max(0, max(len_a, len_b) // 2 - 1)
    a_matches = [False] * len_a
    b_matches = [False] * len_b
    matches = 0

    for i in range(len_a):
        start = max(0, i - match_dist)
        end = min(i + match_dist + 1, len_b)
        for j in range(start, end):
            if b_matches[j] or a[i] != b[j]:
                continue
            a_matches[i] = True
            b_matches[j] = True
            matches += 1
            break

    if matches == 0:
        return 0.0

    transpositions = 0
    k = 0
    for i in range(len_a):
        if not a_matches[i]:
            continue
        while not b_matches[k]:
            k += 1
        if a[i] != b[k]:
            transpositions += 1
        k += 1

    jaro = (
        (matches / len_a)
        + (matches / len_b)
        + ((matches - transpositions / 2.0) / matches)
    ) / 3.0

    prefix = 0
    for ch_a, ch_b in zip(a[:4], b[:4]):
        if ch_a == ch_b:
            prefix += 1
        else:
            break

    return round(min(1.0, jaro + prefix * prefix_weight * (1.0 - jaro)), 4)


def check_revision_mismatch(raw_sku: str, po_part_num: str) -> bool:
    """Detects conflicting ECO revision tags on shared stems (e.g., -01 vs -02)."""
    raw_clean = (raw_sku or "").strip().upper()
    po_clean = (po_part_num or "").strip().upper()
    if not raw_clean or not po_clean:
        return False
    m_raw = _REV_PATTERN_RE.search(raw_clean)
    m_po = _REV_PATTERN_RE.search(po_clean)
    if m_raw and m_po:
        alnum_stem_raw = _NON_ALNUM_RE.sub("", m_raw.group(1))
        alnum_stem_po = _NON_ALNUM_RE.sub("", m_po.group(1))
        if alnum_stem_raw and alnum_stem_raw == alnum_stem_po:
            rev_raw, rev_po = m_raw.group(2), m_po.group(2)
            if rev_raw.isdigit() and rev_po.isdigit():
                return int(rev_raw) != int(rev_po)
            return rev_raw != rev_po
    return False


def detect_numeric_transposition(s1: str, s2: str) -> bool:
    """Detects swapped digits inside numeric tokens (e.g., 6204 vs 6240)."""
    if not s1 or not s2:
        return False
    nums1 = _DIGITS_RE.findall(s1)
    if not nums1:
        return False
    nums2 = _DIGITS_RE.findall(s2)
    if not nums2:
        return False
    for n1 in nums1:
        for n2 in nums2:
            if len(n1) >= 2 and len(n1) == len(n2) and n1 != n2:
                if sorted(n1) == sorted(n2):
                    return True
    return False


def check_dimension_conflict(raw_sku: str, po_sku: str) -> bool:
    """Detects explicit numeric sizing mismatches (e.g., M12 vs M6, 6204 vs 6205)."""
    if not raw_sku or not po_sku:
        return False
    raw_nums_list = _DIGITS_RE.findall(raw_sku)
    if not raw_nums_list:
        return False
    po_nums_list = _DIGITS_RE.findall(po_sku)
    if not po_nums_list:
        return False
    raw_nums = set(raw_nums_list)
    po_nums = set(po_nums_list)
    shared_nums = raw_nums.intersection(po_nums)
    unmatched_raw = raw_nums - shared_nums
    unmatched_po = po_nums - shared_nums
    if unmatched_raw and unmatched_po:
        for n_po in unmatched_po:
            for n_raw in unmatched_raw:
                if len(n_po) == len(n_raw):
                    return True
                if abs(len(n_po) - len(n_raw)) <= 1 and int(n_po) != int(n_raw):
                    return True
    return False


def resolve_supplier_sku(
    raw_sku: str | None,
    po_part_num: str | None = None,
    catalog_part_num: str | None = None,
    catalog_map: Dict[str, str] | None = None,
    ngram_index: Dict[str, Set[str]] | None = None,
) -> Tuple[str, str, float]:
    """
    Reconciles supplier part identifiers to canonical ITEM_MASTER internal_part_num.
    Returns (resolved_part_num, match_method, confidence_score).
    """
    cleaned_raw = (raw_sku or "").strip().upper()
    cleaned_po = (po_part_num or "").strip().upper()
    catalog_target = (catalog_part_num or "").strip().upper()

    if cleaned_po and cleaned_raw == cleaned_po:
        return cleaned_po, "EXACT_MATCH", 1.00

    if cleaned_po and check_revision_mismatch(cleaned_raw, cleaned_po):
        return cleaned_raw, "REVISION_MISMATCH_SUSPECTED", 0.70

    if cleaned_po and detect_numeric_transposition(cleaned_raw, cleaned_po):
        return cleaned_raw, "NUMERIC_TRANSPOSITION_SUSPECTED", 0.65

    alnum_raw = re.sub(r"[^A-Z0-9]", "", cleaned_raw)
    alnum_po = re.sub(r"[^A-Z0-9]", "", cleaned_po)

    if alnum_po and alnum_raw == alnum_po:
        return cleaned_po, "HYPHEN_NORMALIZED", 0.98

    if alnum_po and alnum_raw.endswith(alnum_po) and len(alnum_raw) > len(alnum_po):
        if len(alnum_raw) - len(alnum_po) <= 8:
            return cleaned_po, "VENDOR_PREFIX_STRIPPED", 0.96

    if catalog_target and not detect_numeric_transposition(alnum_raw, catalog_target):
        if alnum_po and re.sub(r"[^A-Z0-9]", "", catalog_target) != alnum_po:
            return catalog_target, "CATALOG_PO_MISMATCH_SUSPECTED", 0.50
        return catalog_target, "VENDOR_CATALOG_ALIAS", 0.95

    active_catalog = catalog_map if catalog_map is not None else KNOWN_SUPPLIER_SKU_ALIASES
    if alnum_raw in active_catalog:
        resolved_cat = active_catalog[alnum_raw]
        if alnum_po and re.sub(r"[^A-Z0-9]", "", resolved_cat) != alnum_po:
            return resolved_cat, "CATALOG_PO_MISMATCH_SUSPECTED", 0.50
        return resolved_cat, "VENDOR_CATALOG_ALIAS", 0.95

    has_dim_conflict = False
    if cleaned_po:
        has_dim_conflict = check_dimension_conflict(cleaned_raw, cleaned_po)
        if not has_dim_conflict:
            po_tokens = [t for t in re.split(r"[-_./\s]", cleaned_po) if len(t) >= 2]
            matched_tokens = sum(1 for tok in po_tokens if tok in alnum_raw)
            if len(po_tokens) >= 2 and matched_tokens >= len(po_tokens) - 1 and (matched_tokens / len(po_tokens)) >= 0.75:
                return cleaned_po, "PO_TOKEN_SIMILARITY", 0.89

            jw_po = jaro_winkler_similarity(alnum_raw, alnum_po)
            if jw_po >= 0.93:
                return cleaned_po, "JARO_WINKLER_FUZZY", round(jw_po, 2)
            if jw_po >= 0.85:
                return cleaned_po, "FUZZY_MATCH_REVIEW_BAND", round(jw_po, 2)

    if alnum_raw and active_catalog:
        if ngram_index is not None:
            active_index = ngram_index
        elif active_catalog is KNOWN_SUPPLIER_SKU_ALIASES:
            active_index = _ALIAS_NGRAM_INDEX
        else:
            active_index = build_ngram_inverted_index(active_catalog)
        query_ngrams = extract_adaptive_ngrams(alnum_raw)
        candidate_overlaps: Dict[str, int] = {}
        for ng in query_ngrams:
            for candidate_key in active_index.get(ng, ()):
                candidate_overlaps[candidate_key] = candidate_overlaps.get(candidate_key, 0) + 1

        best_alias_sku = None
        best_jw = 0.0
        evaluated_keys: Set[str] = set()

        if candidate_overlaps:
            for candidate_key, _ in sorted(candidate_overlaps.items(), key=lambda x: x[1], reverse=True):
                evaluated_keys.add(candidate_key)
                score = jaro_winkler_similarity(alnum_raw, candidate_key)
                if score <= best_jw:
                    continue
                if detect_numeric_transposition(alnum_raw, candidate_key) or check_dimension_conflict(cleaned_raw, candidate_key):
                    continue
                best_jw = score
                best_alias_sku = active_catalog[candidate_key]
                if best_jw >= 0.95:
                    break

        if best_jw < 0.85:
            for alias_key, canonical_sku in active_catalog.items():
                if alias_key in evaluated_keys:
                    continue
                score = jaro_winkler_similarity(alnum_raw, alias_key)
                if score <= best_jw:
                    continue
                if detect_numeric_transposition(alnum_raw, alias_key) or check_dimension_conflict(cleaned_raw, alias_key):
                    continue
                best_jw = score
                best_alias_sku = canonical_sku

        if best_alias_sku:
            resolved_clean = _NON_ALNUM_RE.sub("", best_alias_sku)
            if alnum_po and resolved_clean != alnum_po:
                return best_alias_sku, "CATALOG_PO_MISMATCH_SUSPECTED", 0.50
            if best_jw >= 0.93:
                return best_alias_sku, "JARO_WINKLER_FUZZY", round(best_jw, 2)
            if best_jw >= 0.85:
                return best_alias_sku, "FUZZY_MATCH_REVIEW_BAND", round(best_jw, 2)

    if cleaned_po and not has_dim_conflict:
        po_tokens = [t for t in _SPLIT_TOKEN_RE.split(cleaned_po) if len(t) >= 2]
        raw_tokens = [t for t in _SPLIT_TOKEN_RE.split(cleaned_raw) if len(t) >= 2]
        matched_po = sum(1 for tok in po_tokens if tok in alnum_raw)
        matched_raw = sum(1 for tok in raw_tokens if tok in alnum_po)
        po_ratio = (matched_po / len(po_tokens)) if po_tokens else 0.0
        strong_overlap = (matched_po >= 2 and po_ratio >= 0.50) or (len(po_tokens) == 1 and matched_po == 1)
        if strong_overlap or (jaro_winkler_similarity(alnum_raw, alnum_po) >= 0.82 and matched_raw >= 1):
            return cleaned_po, "PO_LINEAGE_FALLBACK", 0.82

    return cleaned_raw, "UNRESOLVED", 0.00


def parse_asn_date(raw_date_str: str | None, supplier_date_fmt: str | None = "YYYY-MM-DD") -> date | None:
    """Parses ISO, regional delimited, dot, compact EDI, Excel serial, and Unix epoch dates."""
    val = (raw_date_str or "").strip()
    if not val:
        return None

    # Fast path for canonical YYYY-MM-DD strings without trailing time components.
    if len(val) == 10 and val[4] == "-" and val[7] == "-":
        try:
            return date.fromisoformat(val)
        except ValueError:
            return None

    if not re.fullmatch(r"\d{9,10}", val):
        val = re.sub(r"[T\s]\d{1,2}:\d{2}(?::\d{2})?.*$", "", val).strip()

    if re.fullmatch(r"\d{9,10}", val):
        try:
            dt = datetime.fromtimestamp(int(val), tz=timezone.utc).date()
            return dt if 2000 <= dt.year <= 2050 else None
        except (ValueError, OverflowError, OSError):
            return None

    if re.fullmatch(r"\d{5}", val):
        try:
            serial_days = int(val)
            if 35000 <= serial_days <= 65000:
                return date(1899, 12, 30) + timedelta(days=serial_days)
        except (ValueError, OverflowError):
            pass

    edi_match = re.fullmatch(r"(20\d{2})(\d{2})(\d{2})", val)
    if edi_match:
        try:
            return date(int(edi_match.group(1)), int(edi_match.group(2)), int(edi_match.group(3)))
        except ValueError:
            return None

    iso_match = re.fullmatch(r"(\d{4})[-/.](0?[1-9]|1[0-2])[-/.](0?[1-9]|[12]\d|3[01])", val)
    if iso_match:
        try:
            return date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3)))
        except ValueError:
            return None

    for pattern, is_2digit in (
        (r"(\d{1,2})(?:[-/]|\s*\.\s*)(\d{1,2})(?:[-/]|\s*\.\s*)(\d{4})", False),
        (r"(\d{1,2})(?:[-/]|\s*\.\s*)(\d{1,2})(?:[-/]|\s*\.\s*)(\d{2})", True),
    ):
        delim_match = re.fullmatch(pattern, val)
        if delim_match:
            try:
                first = int(delim_match.group(1))
                second = int(delim_match.group(2))
                yr_raw = int(delim_match.group(3))
                year = 2000 + yr_raw if is_2digit else yr_raw
                fmt_pref = (supplier_date_fmt or "DD/MM/YYYY").strip().upper()
                if first > 12:
                    return date(year, second, first)
                if second > 12:
                    return date(year, first, second)
                if fmt_pref.startswith(("MM", "M/", "M-", "M.", "M ")):
                    return date(year, first, second)
                return date(year, second, first)
            except ValueError:
                return None

    val = re.sub(r"\bSept\b", "Sep", val, flags=re.IGNORECASE)
    for fmt in (
        "%d-%b-%Y", "%d/%b/%Y", "%d.%b.%Y", "%d %b %Y", "%d %B %Y",
        "%d-%b-%y", "%d/%b/%y", "%d.%b.%y", "%d %b %y",
        "%d-%B-%Y", "%d/%B/%Y", "%d.%B.%Y",
        "%d-%B-%y", "%d/%B/%y", "%d.%B.%y", "%d %B %y",
        "%d. %b %Y", "%d. %B %Y", "%d. %b %y", "%d. %B %y",
        "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y",
        "%b %d, %y", "%B %d, %y", "%b %d %y", "%B %d %y",
        "%b-%d-%Y", "%B-%d-%Y", "%b-%d-%y", "%B-%d-%y",
        "%b/%d/%Y", "%B/%d/%Y", "%b/%d/%y", "%B/%d/%y",
        "%Y/%m/%d", "%d-%m-%Y",
    ):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue

    return None


def register_duckdb_udfs(
    conn: Any,
    catalog_map: Dict[str, str] | None = None,
    ngram_index: Dict[str, Set[str]] | None = None,
    catalog_version: list[int] | None = None,
) -> None:
    """
    Registers harmonization Python functions inside a DuckDB connection so SQL analytical
    views execute UOM scaling, fuzzy SKU matching, and date disambiguation directly in SQL.
    Safe to call on connections sharing a DuckDB instance: skips creation if already registered
    and reads `catalog_map` and `ngram_index` by reference so runtime catalog updates require
    no re-registration.
    """
    active_catalog = catalog_map if catalog_map is not None else KNOWN_SUPPLIER_SKU_ALIASES
    sku_cache: Dict[Tuple[str | None, str | None, str | None], Dict[str, Any]] = {}
    cache_state: list[Any] = [
        catalog_version[0]
        if catalog_version is not None
        else (dict(active_catalog) if len(active_catalog) <= 256 else len(active_catalog))
    ]

    existing = {
        str(row[0]).lower()
        for row in conn.execute(
            "SELECT function_name FROM duckdb_functions() WHERE function_name LIKE 'udf_%'"
        ).fetchall()
    }

    def _udf_normalize_uom(
        raw_qty: float | None,
        raw_uom: str | None,
        target_uom: str | None,
        pack_size_ea: float | None,
        unit_weight_kg: float | None,
    ) -> float:
        return normalize_uom_quantity(raw_qty, raw_uom, target_uom, pack_size_ea, unit_weight_kg)

    def _udf_resolve_sku(
        raw_sku: str | None,
        po_part_num: str | None,
        catalog_part_num: str | None,
    ) -> Dict[str, Any]:
        if catalog_version is not None:
            cur_ver = catalog_version[0]
            if cache_state[0] != cur_ver:
                sku_cache.clear()
                cache_state[0] = cur_ver
        elif len(active_catalog) <= 256:
            if cache_state[0] != active_catalog:
                sku_cache.clear()
                cache_state[0] = dict(active_catalog)
        else:
            cur_len = len(active_catalog)
            if cache_state[0] != cur_len:
                sku_cache.clear()
                cache_state[0] = cur_len

        cache_key = (raw_sku, po_part_num, catalog_part_num)
        cached = sku_cache.get(cache_key)
        if cached is not None:
            return cached

        part, method, conf = resolve_supplier_sku(
            raw_sku,
            po_part_num,
            catalog_part_num,
            catalog_map=active_catalog,
            ngram_index=ngram_index,
        )
        result = {
            "resolved_part_num": part,
            "sku_match_method": method,
            "sku_confidence": float(conf),
        }
        if len(sku_cache) < 8192:
            sku_cache[cache_key] = result
        return result

    def _udf_parse_asn_date(raw_date_str: str | None, supplier_date_fmt: str | None) -> date | None:
        return parse_asn_date(raw_date_str, supplier_date_fmt or "YYYY-MM-DD")

    if "udf_normalize_uom" not in existing:
        conn.create_function(
            "udf_normalize_uom",
            _udf_normalize_uom,
            ["DOUBLE", "VARCHAR", "VARCHAR", "DOUBLE", "DOUBLE"],
            "DOUBLE",
            null_handling="special",
        )
    if "udf_resolve_supplier_sku" not in existing:
        conn.create_function(
            "udf_resolve_supplier_sku",
            _udf_resolve_sku,
            ["VARCHAR", "VARCHAR", "VARCHAR"],
            "STRUCT(resolved_part_num VARCHAR, sku_match_method VARCHAR, sku_confidence DOUBLE)",
            null_handling="special",
        )
    if "udf_parse_asn_date" not in existing:
        conn.create_function(
            "udf_parse_asn_date",
            _udf_parse_asn_date,
            ["VARCHAR", "VARCHAR"],
            "DATE",
            null_handling="special",
        )
