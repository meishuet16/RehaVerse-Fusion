from app.replay.robustness_experiment import run


def test_fixed_stress_suite_preserves_positive_and_negative_evidence():
    report = run()
    rows = {row["scenario"]: row for row in report["cases"]}
    assert len(rows) == 12 and report["seed"] == 41
    assert rows["known_hold"]["pause_absolute_error_ms"] == 0
    assert rows["multiple_annotated_holds"]["pause_absolute_error_ms"] == 0
    assert rows["slow_continuous_negative"]["false_pause"]
    assert rows["noise_seed41"]["pause_absolute_error_ms"] > 0
    assert "unavailable_reason" in rows["missing"]
    assert "unavailable_reason" in rows["resource_limit"]
    assert "unavailable_reason" in rows["invalid_reference"]
    assert all(row["elapsed_ms"] >= 0 and row["python_peak_bytes"] >= 0 for row in rows.values())
