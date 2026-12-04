import unittest, tempfile
from pathlib import Path
from scripts.run_synthetic_demo import create_lab, execute, verify, fault


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        cls.rows = create_lab(cls.root)
        cls.result = execute(cls.root)

    def test_source_and_kpi_reconciliation(self):
        verify(self.result, self.rows)

    def test_schema_drift(self):
        self.assertTrue(fault(self.root, "schema")["prior_hashes_unchanged"])

    def test_invalid_revenue(self):
        self.assertTrue(fault(self.root, "revenue")["prior_hashes_unchanged"])

    def test_duplicate_date(self):
        self.assertTrue(fault(self.root, "duplicate")["prior_hashes_unchanged"])

    def test_recovery_and_rerun(self):
        fault(self.root, "schema")
        self.assertEqual(execute(self.root), self.result)

    def test_exports_and_dq(self):
        self.assertEqual(self.result["export_count"], 5)
        self.assertEqual(self.result["dq_errors"], 0)
