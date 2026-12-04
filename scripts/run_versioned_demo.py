"""Single-writer synthetic versioned publication lab; legacy runner unchanged."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from scripts.run_synthetic_demo import create_lab, execute, hashes, verify


def utc():
    return datetime.now(timezone.utc).isoformat()


def write_json_atomic(path, payload):
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def current(root):
    p = root / "current.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def publish(root, *, inject_db_lock=False, recovery_of=None):
    root = root.resolve()
    if (
        root == Path(__file__).resolve().parents[1]
        or Path(__file__).resolve().parents[1] in root.parents
    ):
        raise ValueError("OUTPUT_ROOT_MUST_BE_OUTSIDE_REPOSITORY")
    for name in ("staging", "published", "audit"):
        (root / name).mkdir(parents=True, exist_ok=True)
    # Explicitly single writer; a stale lock after process death needs human review.
    lock = root / ".writer.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)
    run_id = str(uuid.uuid4())
    started = utc()
    clock = time.perf_counter()
    stage = None
    committed = False
    sources = []
    rows_in = None
    previous = current(root)
    try:
        if recovery_of is not None:
            if str(uuid.UUID(recovery_of)) != recovery_of:
                raise ValueError("INVALID_RECOVERY_RUN_ID")
            prior = json.loads(
                (root / "audit" / (recovery_of + ".json")).read_text(encoding="utf-8")
            )
            if prior["status"] != "FAILED":
                raise ValueError("RECOVERY_REQUIRES_FAILED_RUN")
        stage = Path(tempfile.mkdtemp(prefix=run_id + "-", dir=root / "staging"))
        rows = create_lab(stage)
        rows_in = len(rows)
        sources = [
            {"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted((stage / "data/raw/shop").glob("*.xlsx"))
        ]
        con = None
        try:
            if inject_db_lock:
                con = sqlite3.connect(stage / "data/processed/ecommerce.db")
                con.execute("BEGIN EXCLUSIVE")
            result = execute(stage)
        finally:
            if con is not None:
                con.rollback()
                con.close()
        verify(result, rows)
        if inject_db_lock:
            raise RuntimeError("FAULT_DID_NOT_TRIGGER")
        output_hashes = hashes(stage)
        record = {
            "run_id": run_id,
            "recovery_of": recovery_of,
            "status": "SUCCESS",
            "started_at": started,
            "finished_at": utc(),
            "duration_seconds": round(time.perf_counter() - clock, 3),
            "sources": sources,
            "rows_in": rows_in,
            "rows_out": result["rows"],
            "dq_errors": result["dq_errors"],
            "result": result,
            "output_hashes": output_hashes,
            "previous_run": previous["run_id"] if previous else None,
        }
        write_json_atomic(stage / "run-result.json", record)
        destination = root / "published" / run_id
        # Directory and pointer are on same local filesystem. Readers follow pointer only.
        os.replace(stage, destination)
        write_json_atomic(root / "current.json", {"run_id": run_id, "path": "published/" + run_id})
        committed = True
        write_json_atomic(root / "audit" / (run_id + ".json"), record)
        return record
    except Exception as exc:
        if committed:
            # Pointer is already committed: never mislabel this as a rollback.
            raise RuntimeError("PUBLISHED_BUT_AUDIT_WRITE_FAILED") from exc
        if (
            isinstance(exc, subprocess.CalledProcessError)
            and "database is locked" in (exc.stderr or "").lower()
        ):
            code = "DATABASE_LOCKED"
        else:
            code = type(exc).__name__
        record = {
            "run_id": run_id,
            "recovery_of": recovery_of,
            "status": "FAILED",
            "started_at": started,
            "finished_at": utc(),
            "duration_seconds": round(time.perf_counter() - clock, 3),
            "sources": sources,
            "rows_in": rows_in,
            "rows_out": None,
            "dq_errors": None,
            "error_code": code,
            "stage_csv_written": bool(stage and (stage / "data/processed/shop_daily.csv").exists()),
            "previous_run": previous["run_id"] if previous else None,
            "pointer_unchanged": current(root) == previous,
        }
        write_json_atomic(root / "audit" / (run_id + ".json"), record)
        return record
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage)
        lock.unlink(missing_ok=True)


def exercise(root):
    first = publish(root)
    assert first["status"] == "SUCCESS"
    pointer = current(root)
    previous = root / pointer["path"]
    before = hashes(previous)
    failed = publish(root, inject_db_lock=True)
    assert failed["status"] == "FAILED" and failed["error_code"] == "DATABASE_LOCKED"
    assert failed["stage_csv_written"] and failed["pointer_unchanged"]
    assert current(root) == pointer and hashes(previous) == before
    recovered = publish(root, recovery_of=failed["run_id"])
    assert recovered["status"] == "SUCCESS" and recovered["result"] == first["result"]
    assert recovered["recovery_of"] == failed["run_id"]
    assert current(root)["run_id"] == recovered["run_id"] and hashes(previous) == before
    assert len(list((root / "published").iterdir())) == 2
    assert len(list((root / "audit").glob("*.json"))) == 3
    assert not list((root / "staging").iterdir())
    return {
        "status": "PASS",
        "scope": "single-writer synthetic versioned publication",
        "first": first,
        "failure": failed,
        "recovered": recovered,
        "previous_hashes_unchanged": True,
        "recovery_matches_baseline": True,
        "published_versions": 2,
        "audit_records": 3,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    if args.root.exists() and any(args.root.iterdir()):
        raise SystemExit("Exercise requires a new or empty external output directory")
    print(json.dumps(exercise(args.root.resolve()), indent=2))
