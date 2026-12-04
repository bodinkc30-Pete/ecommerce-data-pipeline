from scripts.run_versioned_demo import exercise


def test_versioned_publication_survives_locked_database(tmp_path):
    result = exercise(tmp_path)
    assert result["status"] == "PASS"
    assert result["previous_hashes_unchanged"]
    assert result["recovery_matches_baseline"]
    assert result["published_versions"] == 2
    assert result["audit_records"] == 3
