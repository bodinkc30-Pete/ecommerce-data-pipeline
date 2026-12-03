# P05 — Evidence audit, 4 December 2026

## What, why, who, where, when and how

- **What:** KPI reconciliation and fail-fast source/schema/data-quality recovery.
- **Why:** let technical reviewers verify the data-engineering behavior rather than relying on a skill list.
- **Who:** evidence collected and documented with AI assistance at the repository owner's request. No independent candidate assessment is asserted.
- **Where:** existing GitHub-hosted CI; screenshots captured from a clean browser session on the owner's Windows workstation.
- **When:** source run and timestamps are linked below; evidence collection UTC: 2026-12-03T17:28:42+00:00.
- **How:** opened the original public Actions run page, captured its actual UI, verified run ID and source commit in the page, and selected relevant actual job-log excerpts. No fresh runtime or cloud deployment was triggered by the collection itself.

## Result

Six synthetic tests passed. The baseline has three rows, GMV 3000, orders 30 and revenue 2700. Schema drift, invalid revenue and duplicate faults returned exit 1, prior output hashes stayed unchanged, and the recovery matched. Load strategy is FULL_REFRESH.

- [Original workflow run 46867067285](https://github.com/bodinkc30-Pete/ecommerce-data-pipeline/actions/runs/46867067285)
- [Original job 143411121326](https://github.com/bodinkc30-Pete/ecommerce-data-pipeline/actions/runs/46867067285/job/143411121326)
- Tested source commit: 13f48c59fd9b5e1ca483b8654db5d301dec1136e.
- Repository HEAD at evidence collection: 13f48c59fd9b5e1ca483b8654db5d301dec1136e. A subsequent evidence-only commit is not the source commit of the pictured run.

## Direct screenshot — actual GitHub Actions UI

![Direct GitHub Actions run screenshot](ci-direct.png)

The capture shows the actual public workflow overview, not a reconstructed UI. Workflow success is not proof that every possible production failure was tested.

## Selected execution output — browser log viewer

![Browser capture of selected actual execution output](execution-log-view.png)

[Selected timestamped execution log](selected-execution-log.txt). Only relevant public-safe log excerpts were retained; the complete log remains on the original CI job. P02's long E2E JSON is parsed to selected fields for readability. This is not a direct application or terminal screenshot.

## Scope and remaining evidence gaps

Hosted synthetic full-refresh pipeline. Three fault scenarios preserve prior output hashes; recovery matches baseline.

**Next evidence:** Incremental semantics, persistent run audit, direct database output screenshot and ongoing monitoring remain separate work.

Existing architecture diagrams and historical evidence remain unchanged. This audit does not certify production readiness or the candidate's independent competence. No private business data, raw customer files, credentials or new cloud resources were used.

## Integrity

| File | SHA-256 |
|---|---|
| ci-direct.png | 26b930dfaafad5190f8c6c3eef3c6bbce85a88e59b89617be28e06d569637261 |
| execution-log-view.png | b5b39e159850ec6e157ea408f20a31d3c0860d9b4e4b84d0f1bfe065e55fe9e3 |
| selected-execution-log.txt | 0a2d32023c71eb666e77ba6db65255db401d6bdf45ef7d75d7b589e1e73f4b08 |
