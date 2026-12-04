"""Reproduce the existing Excel pipeline in a disposable synthetic workspace."""

from pathlib import Path
import ast, csv, hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile
from contextlib import closing
from datetime import date
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]


def run(root, script, check=True):
    return subprocess.run(
        [sys.executable, script],
        cwd=root,
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=dict(os.environ, PYTHONUTF8="1"),
    )


def create_lab(root):
    shutil.copytree(ROOT / "src", root / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(ROOT / "run_pipeline.py", root)
    for path in ("data/raw/shop", "data/staging", "data/processed"):
        (root / path).mkdir(parents=True)
    tree = ast.parse((root / "src/transform/clean_shop.py").read_text(encoding="utf-8"))
    cols = next(
        ast.literal_eval(n.value)
        for n in ast.walk(tree)
        if isinstance(n, ast.Assign)
        and any(isinstance(x, ast.Name) and x.id == "standard_columns" for x in n.targets)
    )[:-1]
    headers = cols.copy()
    headers[7] = "\u0e23\u0e32\u0e22\u0e44\u0e14\u0e49\u0e23\u0e27\u0e21"
    with (ROOT / "tests/fixtures/shop_daily.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, group in enumerate((rows[:2], rows[2:]), 1):
        wb = Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        for j in range(8):
            ws.append(["SYNTHETIC"])
        ws.append(headers)
        for r in group:
            values = dict(r)
            values["date"] = date.fromisoformat(r["date"])
            for key in r:
                if key != "date":
                    values[key] = float(r[key])
            values["conversion_rate"] = values["orders"] / values["visitors"]
            values["aov"] = values["gmv"] / values["orders"]
            ws.append([values.get(c, 0) for c in cols])
        wb.save(root / f"data/raw/shop/shop-{i}.xlsx")
    return rows


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def inspect(root):
    with closing(sqlite3.connect(root / "data/processed/ecommerce.db")) as c:
        n, gmv, orders, revenue, visitors = c.execute(
            "SELECT count(*),sum(gmv),sum(orders),sum(total_revenue),sum(visitors) FROM shop_daily"
        ).fetchone()
        monthly = c.execute(
            "SELECT substr(date,1,7),sum(gmv),sum(orders) FROM shop_daily GROUP BY 1 ORDER BY 1"
        ).fetchall()
    folder = root / "data/processed/portfolio_outputs"
    traffic = csv_rows(folder / "sample_traffic_conversion_summary.csv")[0]
    channel = csv_rows(folder / "sample_channel_gmv_metrics.csv")[0]
    dq = csv_rows(folder / "sample_data_quality_summary.csv")[0]
    return {
        "rows": n,
        "gmv": gmv,
        "orders": orders,
        "revenue": revenue,
        "visitors": visitors,
        "weighted_conversion_rate": orders / visitors,
        "gmv_per_order": gmv / orders,
        "monthly": [list(r) for r in monthly],
        "export_revenue": float(traffic["total_revenue"]),
        "export_gmv": float(channel["total_shop_gmv"]),
        "export_count": len(list(folder.glob("*.csv"))),
        "dq_errors": sum(int(v) for k, v in dq.items() if k != "total_records"),
    }


def execute(root):
    run(root, "run_pipeline.py")
    run(root, "src/export/export_portfolio_outputs.py")
    return inspect(root)


def verify(r, rows):
    assert r["rows"] == len(rows) == 3
    for key in ("gmv", "orders", "revenue", "visitors"):
        source_key = "total_revenue" if key == "revenue" else key
        assert r[key] == sum(float(row[source_key]) for row in rows)
    assert r["gmv"] == r["export_gmv"] == 3000
    assert r["revenue"] == r["export_revenue"] == 2700
    assert r["orders"] == 30 and r["gmv_per_order"] == 100
    assert r["monthly"] == [["2026-01", 2500, 25], ["2026-02", 500, 5]]
    assert r["export_count"] == 5 and r["dq_errors"] == 0


def hashes(root):
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ("data/staging", "data/processed")
        for p in (root / folder).rglob("*")
        if p.is_file()
    }


def fault(root, kind):
    from openpyxl import load_workbook

    p = root / "data/raw/shop/shop-2.xlsx"
    old = p.read_bytes()
    wb = load_workbook(p)
    ws = wb.active
    if kind == "schema":
        ws.cell(9, 2, "unexpected_header")
    elif kind == "revenue":
        ws.cell(10, 8, "invalid")
    elif kind == "duplicate":
        ws.cell(10, 1, date(2026, 1, 1))
    else:
        raise ValueError(kind)
    wb.save(p)
    wb.close()
    try:
        before = hashes(root)
        failure = run(root, "run_pipeline.py", check=False)
        marker = {
            "schema": "SCHEMA_DRIFT",
            "revenue": "INVALID_REVENUE",
            "duplicate": "DQ_GATE_FAILED",
        }[kind]
        assert failure.returncode != 0 and marker in failure.stderr, failure.stderr
        assert hashes(root) == before
        return {
            "case": kind,
            "exit": failure.returncode,
            "error": marker,
            "prior_hashes_unchanged": True,
        }
    finally:
        p.write_bytes(old)


def main():
    with tempfile.TemporaryDirectory(prefix="p05-demo-") as tmp:
        root = Path(tmp)
        rows = create_lab(root)
        r = execute(root)
        verify(r, rows)
        faults = [fault(root, k) for k in ("schema", "revenue", "duplicate")]
        recovered = execute(root)
        verify(recovered, rows)
        assert recovered == r
        print(
            json.dumps(
                {
                    "mode": "SYNTHETIC_ONLY",
                    "baseline": r,
                    "faults": faults,
                    "recovery_matches": True,
                    "load_strategy": "FULL_REFRESH",
                    "status": "PASS",
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
