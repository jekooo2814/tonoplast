# Tonoplast Feature Inventory

Verified against `HEAD` (`35e7488`, v0.3.7).

| ID | Domain | Feature | Implementation Location | Primary Interfaces |
| :--- | :--- | :--- | :--- | :--- |
| F-01 | Ingestion | CSV (`utf-8-sig`/`utf-8`/`latin-1`, `,`/`;`/`\t`), XLSX/XLSM, and text PDF table loading | `src/tonoplast/ingestion/loader.py` | `load_tabular_file`, `list_excel_sheets` |
| F-02 | Ingestion | YAML-driven column auto-mapping, explicit mapping profiles, stock-bucket modes, type coercion | `src/tonoplast/ingestion/loader.py`, `rule_packs.py`, `rules/*.yml` | `validate_and_prepare_table`, `parse_mapping_profile`, `POST /api/v1/ingest/{table_name}` |
| F-03 | Ingestion | Blank/example CSV & multi-sheet XLSX starter templates | `src/tonoplast/ingestion/loader.py`, `api/server.py` | `GET /api/v1/templates`, `GET /api/v1/templates/{table}` |
| F-04 | Harmonizer | Pack/weight/volume/length/hardware UOM normalization & DuckDB UDF | `src/tonoplast/engine/harmonizer.py`, `rules/10_uom_synonyms.yml` | `normalize_uom_quantity`, `udf_normalize_uom` |
| F-05 | Harmonizer | Guarded SKU matching (exact, revision, transposition, hyphen, prefix, xref, Jaro-Winkler + n-grams) | `src/tonoplast/engine/harmonizer.py` | `resolve_supplier_sku`, `udf_resolve_supplier_sku` |
| F-06 | Harmonizer | Multi-format regional/EDI/serial/epoch date parsing & DuckDB UDF | `src/tonoplast/engine/harmonizer.py` | `parse_asn_date`, `udf_parse_asn_date` |
| F-07 | Inventory | True ATP & Phantom Stock reconciliation | `src/tonoplast/engine/views.sql` (`vw_inventory_true_atp`) | `GET /api/v1/inventory` |
| F-08 | BOM / MRP | Recursive N-level BOM explosion (depth ≤ 10, cycle guard), starvation hours & stoppage exposure | `src/tonoplast/engine/views.sql` (`vw_bom_line_starvation_risk`, `vw_exposure_summary`) | `GET /api/v1/starvation`, `GET /api/v1/summary` |
| F-09 | Triage | Deduplicated ASN lineage & prioritized exception dispatch queue | `src/tonoplast/engine/views.sql` (`vw_asn_harmonized_lineage`, `vw_triage_dispatch_queue`) | `GET /api/v1/triage` |
| F-10 | Overrides & Audit | Manual override approval, single-line rollback, full reset, SHA-256 hash-chained ledger | `src/tonoplast/engine/client.py` | `POST /api/v1/overrides`, `DELETE /api/v1/overrides/{id}`, `GET /api/v1/audit` |
| F-11 | Simulation | Session-isolated What-If disruption planner & 4-stage additive attribution waterfall | `src/tonoplast/engine/client.py`, `views.sql` (`SIMULATION_PARAMETERS`) | `POST /api/v1/simulate` |
| F-12 | 3-Way AP | `PO ↔ ASN/GRN ↔ Supplier Invoice` reconciliation (duplicates, rate, cumulative GRN overbill, short delivery) | `src/tonoplast/engine/views.sql` (`vw_ap_three_way_reconciliation`), `client.py` | `GET /api/v1/ap-discrepancies` |
| F-13 | Export | 6-sheet Excel reconciliation workbook export | `src/tonoplast/engine/client.py` (`export_reconciliation_workbook`) | `GET /api/v1/export/reconciliation`, `tonoplast audit` |
| F-14 | SQL Inspector | Read-only DuckDB SQL console & schema browser | `src/tonoplast/api/server.py`, `AuditSqlTab.tsx`, `ExplorerPane.tsx` | `POST /api/v1/sql/query`, `GET /api/v1/schemas` |
| F-15 | CLI & Desktop | CLI (`serve`, `validate`, `audit`, `desktop`), multi-workspace OS storage, `pywebview` titlebar, self-updater | `src/tonoplast/cli.py`, `desktop/launcher.py`, `workspaces.py`, `updater.py` | `tonoplast`, `tonoplast-desktop`, `/api/v1/workspace/*`, `/api/v1/desktop/*` |
| F-16 | Extensibility | Open-core entry-point plugin registry (`ConnectorPlugin`, `AuthProvider`, `NotificationSink`) & API key / upload guards | `src/tonoplast/engine/plugins.py`, `api/server.py` | `tonoplast.plugins` entry points, `TONOPLAST_API_KEY` |
| F-17 | Cockpit SPA | React + TypeScript workbench (Activity Rail, Explorer, Command Palette, 6 Views, Status Bar) | `frontend/src/*` → `src/tonoplast/web_dist/` | `GET /` |
