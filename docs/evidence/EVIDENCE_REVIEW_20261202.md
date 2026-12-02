# P05 reproducibility and KPI evidence — 2026-12-02

## Scope
AI-assisted development/execution requested by repository owner. Starting commit 4e64d2d591baa5e4efeb2e1237de7283fa67d28e. Tracked-only archive, Python 3.12.10, pandas 3.1.2, openpyxl 3.1.5. Only two generated synthetic Excel files. No original workbook/database used. Historical two screenshots inspected: 105-row DQ snapshot and aggregate analytics; not current run and not verified against private source. No historical CSV overwritten.

## Changes
- Added synthetic CSV fixture and generator using original Excel sheet/header-position contract, isolated temporary workspace, existing Transform -> Load -> Analytics and separate export script.
- Found same-schema flag was only informational and invalid revenue was silently filled with zero. Now no source and inter-file schema mismatch fail explicitly; invalid revenue fails instead of replacing it with zero. Pre-output DQ gate checks missing/duplicate dates, missing/non-finite/negative numeric fields and nonempty data. One shop/day grain; not multi-platform deduplication.
- Guard zero orders in analytics. Existing unweighted average conversion/AOV reports retained. Weighted ratio in lab calculated separately as SUM(orders)/SUM(visitors); not claimed equivalent to platform conversion definition.
- Actual source/SQLite/export reconciliation: 3 rows, GMV 3000, revenue 2700, orders 30, visitors 270, GMV/order 100; five exports, zero listed DQ findings. Monthly GMV 2500/500; orders 25/5.
- Fault tests changed second workbook schema, invalid revenue, and duplicate date. All exited 1 before writing output; prior staging/processed DB and report hashes unchanged. Restored workbook; full-refresh recovery matched baseline. Not incremental, and not proof of atomic recovery after load/export failures.
- 6 tests passed in 7.631s; first CI workflow added. Local result distinct from hosted CI.

## Evidence
[Actual JSON](2026-12-02/verification.json), [test log](2026-12-02/tests.txt), [browser log-view capture](2026-12-02/reconciliation-recovery-log-view.png). Screenshot is a browser view of actual output, not a direct terminal or SQL client capture.

## Reproduce
Install requirements in a dedicated environment, run python scripts/run_synthetic_demo.py and python -m unittest discover -s tests -v. No private workbook required.

## Interview and gaps
HR: business goal, actual contribution, synthetic vs historical scope. DE: file contract, DQ gate, safe failure, load and replay. DA: GMV vs revenue, weighted vs simple average, reconciliation and metric grain. QA: negative cases, prior hashes, expected vs actual. Remaining: validate canonical first-file header ordering against approved real source contract, verify private source compatibility with stricter rules, stable shop/platform grain, integer count and business-specific rate rules, incremental load, persistent audit/alerts, atomic publication after downstream failure, scale testing, Power BI, direct terminal/SQL screenshots and independent candidate demonstration. No employer production claims.
