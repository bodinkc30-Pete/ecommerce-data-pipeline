# P05 Pandas vs Polars — measured synthetic benchmark (5 December 2026)

## Scope and method
Actual isolated local Windows ROG execution: Intel Core i9-14900HX, 24 cores / 32 logical CPUs, 15.62 GiB usable RAM, Python 3.12.10, Pandas 3.0.5, Polars 1.44.2, PyArrow 26.0.1. 1,000-row smoke passed (4 runs), then 100k and 1M rows, CSV and Parquet, both engines, three repeats per cell (24 runs). Seed 20261205. All data fictional. No 10M or Spark comparison: resource/workload boundary; not a cluster benchmark.

Input order-grain dataset uses equal integer types, nullable qty and exact duplicate rows; deterministic SKU dimension, left join, duplicate removal, invalid/NULL and unknown-key checks, cancellation filtering, integer satang aggregation by day/category, fixed int64 output schema and Snappy Parquet. Polars uses lazy scan/dedup/join with streaming collect, followed by eager quality and group aggregation. Its input count may require an extra scan. Pandas uses eager read/dedup/join/group. Both engines write normalized Parquet with the same PyArrow schema. The driver verifies equality of counts, sums, schema and normalized group hash for all runs; it does not compare every row of an intermediate output.

Worker wall excludes process startup/imports, includes read/scan, transform and Parquet write; process-wall including startup/verification is available in raw results. CPU is process CPU time (includes threads); RSS sampled every 10 ms, includes imports, possible shared-page double count, not an exact allocator peak. Median and range over three runs; alternating engine order; warm filesystem cache not controlled. Four requested thread cap, not identical threading implementation. Polars scan and transformation are fused; separate pure I/O time is not directly comparable. No floating-point tolerance required for integer amounts.

## Actual results
| Input | Format | Engine | Median s (min-max) | CPU s median | Peak sampled RSS MiB | Rows/s median |
|---:|---|---|---:|---:|---:|---:|
| 100,000 | csv | pandas 3.0.5 | 0.396 (0.323-0.457) | 0.359 | 112.8 | 252,391 |
| 100,000 | csv | polars 1.44.2 | 0.654 (0.634-0.685) | 0.531 | 192.6 | 153,006 |
| 100,000 | parquet | pandas 3.0.5 | 0.093 (0.087-0.119) | 0.094 | 121.7 | 1,079,257 |
| 100,000 | parquet | polars 1.44.2 | 0.665 (0.559-0.670) | 0.516 | 191.2 | 150,464 |
| 1,000,000 | csv | pandas 3.0.5 | 2.930 (2.807-3.079) | 2.812 | 282.6 | 341,306 |
| 1,000,000 | csv | polars 1.44.2 | 0.786 (0.764-0.818) | 1.219 | 532.0 | 1,273,036 |
| 1,000,000 | parquet | pandas 3.0.5 | 0.490 (0.477-0.565) | 0.531 | 341.8 | 2,042,495 |
| 1,000,000 | parquet | polars 1.44.2 | 0.797 (0.778-0.800) | 1.203 | 552.4 | 1,254,533 |


## Reconciliation
| Input rows | Duplicate rows | NULL qty* | Invalid | Cancelled | Accepted | Amount satang | Group rows |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 100,000 | 1,000 | 1,021 | 3,590 | 8,671 | 86,739 | 2,184,051,614 | 310 |
| 1,000,000 | 10,000 | 10,207 | 35,877 | 86,738 | 867,385 | 21,802,371,625 | 310 |

*NULL qty is included in invalid; do not add it again. All twelve observations per size match in both formats and both engines. Input count equals duplicates + invalid + cancelled + accepted.

## Engineering decision
For this synthetic 1M CSV workload Polars reduces median wall time from 2.930 to 0.786 s (3.73x throughput), but median sampled RSS increases from 282.6 to 532.0 MiB. Pandas wins both 100k comparisons and 1M Parquet in this run. Retain original Pandas/Excel/SQLite daily ETL; Polars is an optional benchmarked alternative only for a future high-volume CSV workload. Do not claim production speedup or replace Spark.

## Reproduce
Use the separate benchmark environment (no change to the main ETL dependencies):
```bash
cd benchmarks
uv sync --locked --python 3.12
uv run --locked python benchmark.py /path/to/isolated-output --sizes 1000 --repetitions 1
uv run --locked python benchmark.py /path/to/isolated-output --sizes 100000 1000000 --repetitions 3
```

[Raw observations](raw-results.json) | [CSV summary](results.csv) | [Runtime methodology](benchmark-result.json)

Generated CSV/Parquet inputs and outputs are deliberately excluded from Git; use isolated output directory. AI-assisted lab, not independently completed candidate work. No paid cloud resources.
