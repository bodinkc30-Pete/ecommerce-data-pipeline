# P05 reliability follow-up — 5 December 2026

## Actual legacy failure
A disposable synthetic lab was first loaded normally. A valid changed source workbook was then supplied while SQLite was held in an EXCLUSIVE transaction. The original full-refresh runner exited nonzero with database is locked. The two CSV files in staging/processed had changed, while the database remained unchanged; recovery after release produced GMV 3200, then restoring the original source returned the original 3000 GMV baseline. This is a pre-existing partial-publication boundary, not a regression introduced by Ruff or uv.

## Optional single-writer versioned publication lab
The original runner remains unchanged apart from verified formatting. The new scripts.run_versioned_demo module creates an isolated synthetic workspace, executes the original ETL and validates before moving results to a unique published run directory. Only then does it replace current.json. Consumers must follow that pointer, never staging files. A separate audit record tracks each attempt, with Run ID, source hashes, rows, duration and error category. Failed staging is removed; published old versions remain.

Observed:
- First: d75a1d27-06cc-4adb-bd08-08d3af54d346 SUCCESS, 3 rows, zero DQ errors.
- Failure: d7fbbce2-7105-4cce-9dad-f6bd6545a033 FAILED, DATABASE_LOCKED; staging CSV was written but the publication pointer and previous output hashes were unchanged.
- Recovery: 098394f6-beb1-4e60-a202-415181e81e88 SUCCESS; recovery_of points to the failed run; baseline metrics matched.
- Two published versions, three audit records; no residual staging. The local Python 3.14 pytest suite passed 9 tests.
- The underlying legacy partial-write issue remains if users run the direct original full-refresh command. No live deployment, distributed locking, multiwriter, fsync/power-loss durability or production SLA is asserted. An interrupted publisher may leave a stale writer lock or orphan directory; manual investigation required. A pointer commit followed by audit-write failure is separately surfaced. Output versions are immutable by convention, not by filesystem ACL.

## Reproduce
Run uv sync --locked, then uv run --locked python -m scripts.run_versioned_demo with a new empty external output directory, or uv run --locked pytest -q tests/test_versioned_publication.py. Never use private data for this synthetic lab. Rollback: retain legacy runner and select the previous verified published version only in the optional lab.

[Legacy diagnostic](db-lock-diagnostic.json) | [Versioned run result](versioned-result.json)

![Actual run-result viewer](versioned-recovery-log-view.png)
