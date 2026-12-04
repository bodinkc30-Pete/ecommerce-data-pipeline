"""Synthetic event-grain benchmark; not the original daily Excel pipeline."""

import argparse
import csv
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

SCHEMA = ["order_id", "sku_id", "qty", "price_satang", "status", "day"]
SEED = 20261205


def arrow_schema():
    import pyarrow as pa

    return pa.schema([(c, pa.string() if c == "status" else pa.int64()) for c in SCHEMA])


def generate(root, n):
    import numpy as np
    import pyarrow as pa
    import pyarrow.csv as pc
    import pyarrow.parquet as pq

    rng = np.random.default_rng(SEED)
    ids = np.arange(n, dtype=np.int64)
    duplicates = n // 100
    if duplicates:
        ids[-duplicates:] = ids[:duplicates]
    sku = rng.integers(0, 1000, n, dtype=np.int64)[ids]
    sku[ids % 127 == 0] = -1
    qty = rng.integers(1, 5, n, dtype=np.int64)[ids]
    qty[ids % 103 == 0] = -1
    price = rng.integers(100, 20000, n, dtype=np.int64)[ids]
    price[ids % 113 == 0] = -1
    day = rng.integers(1, 32, n, dtype=np.int64)[ids]
    table = pa.Table.from_arrays(
        [
            pa.array(ids),
            pa.array(sku),
            pa.array(qty, mask=ids % 97 == 0),
            pa.array(price),
            pa.array(np.where(ids % 11 == 0, "CANCELLED", "SUCCESS")),
            pa.array(day),
        ],
        schema=arrow_schema(),
    )
    root.mkdir(parents=True, exist_ok=True)
    pc.write_csv(table, root / f"input-{n}.csv")
    pq.write_table(table, root / f"input-{n}.parquet", compression="snappy")
    return {
        "rows": n,
        "seed": SEED,
        "csv_bytes": (root / f"input-{n}.csv").stat().st_size,
        "parquet_bytes": (root / f"input-{n}.parquet").stat().st_size,
    }


def pandas_transform(path):
    import pandas as pd

    dtypes = {c: "string" if c == "status" else "Int64" for c in SCHEMA}
    start = time.perf_counter()
    if path.suffix == ".csv":
        df = pd.read_csv(path, dtype=dtypes)
    else:
        df = pd.read_parquet(path).astype(dtypes)
    read_s = time.perf_counter() - start
    n = len(df)
    df = df.drop_duplicates("order_id", keep="first")
    dim = pd.DataFrame({"sku_id": pd.Series(range(1000), dtype="Int64")})
    dim["category"] = dim["sku_id"] % 10
    df = df.merge(dim, on="sku_id", how="left", validate="many_to_one")
    valid = (df.qty.notna() & (df.qty > 0) & (df.price_satang >= 0) & df.category.notna()).fillna(
        False
    )
    accepted = df.loc[valid & (df.status == "SUCCESS")].copy()
    accepted["amount_satang"] = accepted.qty * accepted.price_satang
    grouped = (
        accepted.groupby(["day", "category"], as_index=False)
        .agg(
            orders=("order_id", "size"),
            qty=("qty", "sum"),
            amount_satang=("amount_satang", "sum"),
        )
        .sort_values(["day", "category"])
    )
    metrics = {
        "rows_in": n,
        "duplicates": n - len(df),
        "null_qty": int(df.qty.isna().sum()),
        "invalid": int((~valid).sum()),
        "cancelled": int((valid & (df.status == "CANCELLED")).sum()),
        "accepted": len(accepted),
        "amount_satang": int(accepted.amount_satang.sum()),
    }
    return [tuple(map(int, x)) for x in grouped.itertuples(index=False, name=None)], metrics, read_s


def polars_transform(path):
    import polars as pl

    schema = {c: pl.String if c == "status" else pl.Int64 for c in SCHEMA}
    # Lazy scan, projection, dedup and join; collect using streaming engine.
    if path.suffix == ".csv":
        lf = pl.scan_csv(path, schema=schema)
    else:
        lf = pl.scan_parquet(path)
    dim = pl.DataFrame({"sku_id": range(1000)}).with_columns(
        (pl.col("sku_id") % 10).alias("category")
    )
    n = lf.select(pl.len()).collect(engine="streaming").item()
    df = (
        lf.unique(subset=["order_id"], keep="first")
        .join(dim.lazy(), on="sku_id", how="left")
        .collect(engine="streaming")
    )
    valid = (
        pl.col("qty").is_not_null()
        & (pl.col("qty") > 0)
        & (pl.col("price_satang") >= 0)
        & pl.col("category").is_not_null()
    ).fill_null(False)
    df = df.with_columns(valid.alias("valid"))
    accepted = df.filter(pl.col("valid") & (pl.col("status") == "SUCCESS")).with_columns(
        (pl.col("qty") * pl.col("price_satang")).alias("amount_satang")
    )
    grouped = (
        accepted.group_by("day", "category")
        .agg(
            pl.len().alias("orders"),
            pl.col("qty").sum(),
            pl.col("amount_satang").sum(),
        )
        .sort("day", "category")
    )
    metrics = {
        "rows_in": n,
        "duplicates": n - df.height,
        "null_qty": df["qty"].null_count(),
        "invalid": df.filter(~pl.col("valid")).height,
        "cancelled": df.filter(pl.col("valid") & (pl.col("status") == "CANCELLED")).height,
        "accepted": accepted.height,
        "amount_satang": accepted["amount_satang"].sum(),
    }
    return grouped.rows(), metrics, None


def worker(engine, path, output):
    import pyarrow as pa
    import pyarrow.parquet as pq

    if engine == "pandas":
        import pandas as lib

        fn = pandas_transform
    else:
        import polars as lib

        fn = polars_transform
    start = time.perf_counter()
    cpu = time.process_time()
    records, metrics, read_s = fn(path)
    transform_end = time.perf_counter()
    names = ["day", "category", "orders", "qty", "amount_satang"]
    schema = pa.schema([(c, pa.int64()) for c in names])
    table = pa.Table.from_pylist([dict(zip(names, x, strict=True)) for x in records], schema=schema)
    pq.write_table(table, output, compression="snappy")
    wall = time.perf_counter() - start
    cpu_s = time.process_time() - cpu
    assert pq.read_schema(output) == schema
    assert pq.read_table(output).equals(table)
    assert metrics["rows_in"] == sum(
        metrics[k] for k in ["duplicates", "invalid", "cancelled", "accepted"]
    )
    assert sum(x[2] for x in records) == metrics["accepted"]
    assert sum(x[4] for x in records) == metrics["amount_satang"]
    normalized = hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()
    print(
        json.dumps(
            {
                "engine": engine,
                "version": lib.__version__,
                "format": path.suffix[1:],
                "wall_seconds": wall,
                "cpu_seconds": cpu_s,
                "read_seconds": read_s,
                "read_transform_seconds": transform_end - start,
                "output_schema": str(schema),
                "output_rows": len(records),
                "normalized_sha256": normalized,
                "rows_per_second": metrics["rows_in"] / wall,
                **metrics,
            }
        )
    )


def controller(root, sizes, repetitions):
    import psutil

    records = []
    inputs = []
    root.mkdir(parents=True, exist_ok=True)
    env = dict(
        os.environ,
        POLARS_MAX_THREADS="4",
        OMP_NUM_THREADS="4",
        OPENBLAS_NUM_THREADS="4",
        MKL_NUM_THREADS="4",
        PYTHONUTF8="1",
    )
    equal_keys = [
        "output_schema",
        "output_rows",
        "normalized_sha256",
        "rows_in",
        "duplicates",
        "null_qty",
        "invalid",
        "cancelled",
        "accepted",
        "amount_satang",
    ]
    for n in sizes:
        if psutil.virtual_memory().available < 2 * 1024**3:
            raise RuntimeError("Less than 2 GiB available; stop before larger benchmark")
        inputs.append(generate(root, n))
        expected = None
        for fmt in ["csv", "parquet"]:
            for rep in range(repetitions):
                for engine in ["pandas", "polars"] if rep % 2 == 0 else ["polars", "pandas"]:
                    if psutil.virtual_memory().available < 1024**3:
                        raise RuntimeError("Available RAM below 1 GiB; stop")
                    path = root / f"input-{n}.{fmt}"
                    out = root / f"output-{n}-{fmt}-{engine}-{rep}.parquet"
                    start = time.perf_counter()
                    proc = subprocess.Popen(
                        [sys.executable, __file__, "--worker", engine, str(path), str(out)],
                        env=env,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                    ps = psutil.Process(proc.pid)
                    peak = 0
                    while proc.poll() is None:
                        try:
                            peak = max(
                                peak,
                                sum(
                                    x.memory_info().rss for x in [ps, *ps.children(recursive=True)]
                                ),
                            )
                        except psutil.Error:
                            pass
                        time.sleep(0.01)
                    stdout, stderr = proc.communicate()
                    assert proc.returncode == 0, stderr
                    r = json.loads(stdout)
                    r.update(
                        n=n,
                        repetition=rep + 1,
                        peak_sampled_rss_mib=peak / 1048576,
                        process_wall_seconds=time.perf_counter() - start,
                    )
                    key = {k: r[k] for k in equal_keys}
                    if expected is None:
                        expected = key
                    assert key == expected, (n, fmt, engine, key, expected)
                    assert r["duplicates"] == n // 100
                    records.append(r)
                    (root / "raw-results.json").write_text(json.dumps(records, indent=2))
                    print(
                        n,
                        fmt,
                        engine,
                        rep + 1,
                        round(r["wall_seconds"], 3),
                        round(r["peak_sampled_rss_mib"], 1),
                        "EQUAL",
                        flush=True,
                    )
    summary = []
    for n in sizes:
        for fmt in ["csv", "parquet"]:
            for engine in ["pandas", "polars"]:
                rows = [
                    r for r in records if (r["n"], r["format"], r["engine"]) == (n, fmt, engine)
                ]
                result = {
                    "n": n,
                    "format": fmt,
                    "engine": engine,
                    "runs": len(rows),
                    "version": rows[0]["version"],
                }
                for field in [
                    "wall_seconds",
                    "cpu_seconds",
                    "peak_sampled_rss_mib",
                    "rows_per_second",
                    "process_wall_seconds",
                ]:
                    a = [r[field] for r in rows]
                    result[field + "_median"] = statistics.median(a)
                    result[field + "_min"] = min(a)
                    result[field + "_max"] = max(a)
                summary.append(result)
    with (root / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    info = {
        "seed": SEED,
        "platform": platform.platform(),
        "python": sys.version,
        "logical_cpus": psutil.cpu_count(),
        "ram_gib": psutil.virtual_memory().total / 1024**3,
        "input": inputs,
        "runs": len(records),
        "status": "PASS",
        "equivalence": "all metrics, output schema and normalized group output match across both formats and engines",
        "timing": "worker wall excludes process startup and engine import, includes scan/read, transform, and write Parquet; process_wall includes startup and verification; CPU user+system process time; sampled RSS every 10 ms; no cold-cache claim; 4 requested engine thread cap",
        "polars": "lazy scan/dedup/join with collect(engine=streaming), then eager DQ and aggregation; no claim all operators stream",
        "scope": "synthetic order event grain; not the P05 daily Excel workload or proof of production speedup",
    }
    (root / "benchmark-result.json").write_text(json.dumps(info, indent=2))
    print("BENCHMARK_PASS", len(records), "runs", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("root", type=Path)
        parser.add_argument("--sizes", type=int, nargs="+", default=[100_000, 1_000_000])
        parser.add_argument("--repetitions", type=int, default=3)
        args = parser.parse_args()
        controller(args.root, args.sizes, args.repetitions)
