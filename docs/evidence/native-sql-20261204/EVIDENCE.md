# P05 — Fresh native SQL evidence, 4 December 2026

## Result and scope

Fresh execution of the existing synthetic Excel to SQLite full-refresh lab. Three rows, GMV 3000, 30 orders, revenue 2700, 270 visitors, zero DQ errors, five exports. Three injected faults (schema, revenue, duplicate) rejected with prior output hashes unchanged; recovered output matched baseline. The native SQL client screenshot shows monthly and total KPIs and integrity_check ok. Not an incremental load or real business financial report.

Runtime: isolated local synthetic lab, Windows, Python SQLite CLI or actual PostgreSQL psql. Captured the dedicated native console window itself; no reconstructed log viewer. AI-assisted execution and collection at the repository owner's request; not an independently completed candidate test.

Source commit: 611e3665cc36f8fab137708ab204370003c43b43. No raw company data, private database or secret keys published. No new paid cloud resource.

## Reproduce

Use python scripts/run_synthetic_demo.py in the repository's configured Python environment. To inspect the same fictional output, use its create_lab(), execute(), verify() and fault() helpers in an isolated workspace, then query data/processed/ecommerce.db with python -m sqlite3. Source and export measures are compared by verify().

[Machine-readable run result](result.json)

## Actual SQL: daily and monthly KPI reconciliation

![Actual SQL: daily and monthly KPI reconciliation](kpi.png)

## Integrity

| File | SHA-256 |
|---|---|
| kpi.png | 02659d87c90a8b5b065e597de4db25023a5a35bbbed110d5ed34ec7f2299cee0 |
| result.json | 28c6ff907930aad9c3a25e023f489180b517460834ae7462fa2d7c66f12beb91 |
