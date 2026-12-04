# P05 engineering standards pilot — 5 December 2026

## Scope
Isolated Git worktree, baseline commit 8bc3c3d109a1b53965ead3af3e44738a4eecb2ba. Existing Pandas, Excel/OpenPyXL and SQLite full-refresh architecture retained. AI-assisted lab implementation, not production or independent candidate work. No company source data. No additional paid resources.

## Verified before/after
| Check | Before | Pilot |
|---|---:|---:|
| Ruff findings (E7, E9, F) | 29 | 0 |
| Tests | 6 unittest | 8 pytest (6 existing + 2 new) |
| Python | existing 3.14.6 | locked 3.12.10 and 3.14.6 |
| Dependency lock | none | uv.lock |
| Synthetic rows | 3 | 3 |
| GMV | 3000 | 3000 |
| Revenue | 2700 | 2700 |
| Orders | 30 | 30 |
| DQ errors | 0 | 0 |
| Full demo sampled wall seconds | 9.221 | 9.08 |
| Peak sampled process-tree RSS (MiB) | 150.79 | 149.88 |
| Observed CPU seconds (lower bound) | 6.438 | 6.484 |

Single profile run per side using the same locked Python 3.14 interpreter, 50 ms RSS samples (sum over process tree, possible shared-page double count), sampled CPU lower bound. Not a speed improvement claim; workload is tiny and includes fault injection and recovery. Phase 2 engine benchmarking has not yet been accepted.

Ruff formatting retained equivalent Python AST for all eight original source files. One documented inline E721 suppression preserves vectorized exact-type comparison rather than changing logic. Existing six tests retained; new pytest cases demonstrate missing sources and negative GMV fail before modifying previous artifacts, plus recovery from negative GMV. Full synthetic demo equals baseline on both Python versions. Old requirements.txt and existing CI job retained for backward compatibility. Locked CI matrix added; hosted outcome must be checked separately.

## Reproduce
From this pilot branch:
```bash
uv sync --locked --python 3.12
uv run --locked ruff check src scripts tests run_pipeline.py
uv run --locked ruff format --check src scripts tests run_pipeline.py
uv run --locked pytest -q
uv run --locked python scripts/run_synthetic_demo.py
```
Repeat with Python 3.14 in a separate clean environment. For previous source, checkout baseline commit in a separate worktree. Use original requirements and unittest commands. Do not run the private pipeline against real inputs. Rollback: remain on main/baseline; abandon the pilot branch or revert the scoped pilot commit after merge (no DB migration or cloud change).

## Before and after screenshots
The two images are browser captures of actual selected local execution logs, not direct native terminal UI. Initial native console screenshots were too small and rejected.

![Before](before-log-view.png)

![After](after-log-view.png)

[Baseline](baseline.json) | [Measured profile](profile.json) | [Python 3.14 pytest](new-pytest.txt) | [Python 3.12 pytest](pytest312.txt) | [Full demo](demo312.txt)

## Integrity
- after-log-view.png: 03ab14701fe6da0416440229b02d83e892f8bfb9b41e83815a9ecbe473a8b7cf
- after-ruff.txt: a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0
- baseline.json: a5c84816f0d430c97b3b12c85617593904f50f82a0e0ce159952109fc3618e1f
- before-log-view.png: 285858d3b416cdd2df566770639a5a8ebac8c15b5f9817dfe50edc9488f044a9
- before-ruff.txt: f8a8d8d3e516deedeb5e378456998bd86d0ebea31e8cea380a74a6b1edc9a8ca
- before-unittest.txt: bf38d8d6ddf2bbfaba583da5580a389c21e47e77b9b967add3c2c2f668725ce4
- demo312.txt: 921daf6dd20a9010bd83adc9ca0639508c7f3d0cdc76b0645d054ee8c4f67938
- locked-versions.txt: 5c40821e1de6ea46c1f8c65812191dbbfbcb0d1f165489bf926a600cabe6a372
- new-format.txt: 38e84e0948ed804ef5b17840dd465124bf6e79a3716b4cdf09673cd6837f2df5
- new-lint.txt: a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0
- new-pytest.txt: 11fcac3097134da11902dcea245b2a7441de73e5f54fb97aaf2ab54b639d2f43
- phase1-local.json: 071b5069c7be72433392936ebde82bf3e9f3125fb7c6387c84a9760bede99239
- profile.json: 8b6d41f271bd7af5e452779875aa453e9932254f9e85dc6a69727fa4215b7246
- pytest312.txt: 9e030a42531f956c8990dbeea1dcb802195dd80f17349a2ea47f78578d8b3b0a

## Subsequent pilot work

[Actual engine benchmark](../../../benchmarks/benchmark_report.md) | [SQLite fault diagnosis and versioned recovery](RELIABILITY.md) | [Phase 1 hosted CI](https://github.com/bodinkc30-Pete/ecommerce-data-pipeline/actions/runs/47400675246)

![Actual benchmark result viewer](benchmark-results-log-view.png)

![Direct phase 1 GitHub Actions page](phase1-ci-direct.png)
