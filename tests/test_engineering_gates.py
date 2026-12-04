from openpyxl import load_workbook

from scripts.run_synthetic_demo import create_lab, execute, hashes, run


def test_missing_sources_preserve_previous_output(tmp_path):
    create_lab(tmp_path)
    baseline = execute(tmp_path)
    previous = hashes(tmp_path)
    for path in (tmp_path / "data/raw/shop").glob("*.xlsx"):
        path.unlink()
    failed = run(tmp_path, "run_pipeline.py", check=False)
    assert failed.returncode != 0
    assert "NO_SOURCE_FILES" in failed.stderr
    assert hashes(tmp_path) == previous
    assert baseline["rows"] == 3


def test_negative_gmv_preserves_previous_output_and_recovers(tmp_path):
    create_lab(tmp_path)
    baseline = execute(tmp_path)
    previous = hashes(tmp_path)
    path = tmp_path / "data/raw/shop/shop-2.xlsx"
    original = path.read_bytes()
    workbook = load_workbook(path)
    workbook.active.cell(10, 2, -1)
    workbook.save(path)
    workbook.close()
    failed = run(tmp_path, "run_pipeline.py", check=False)
    assert failed.returncode != 0
    assert "DQ_GATE_FAILED" in failed.stderr
    assert hashes(tmp_path) == previous
    path.write_bytes(original)
    assert execute(tmp_path) == baseline
