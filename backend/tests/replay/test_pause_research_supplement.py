from app.replay.pause_research_data import scenarios
from app.replay.pause_research_supplement import pairwise, reconstruction_disagreement


def test_pairwise_only_compares_shared_numeric_cases():
    rows = [
        {"id": "a", "method": "M1", "numeric": False},
        {"id": "b", "method": "M1", "numeric": False},
    ]
    assert pairwise(rows)["M1_M2"] == {"M1": {}, "M2": {}}


def test_reconstruction_diagnostic_is_deterministic_and_bounded():
    result = reconstruction_disagreement(scenarios("development"))
    assert result == reconstruction_disagreement(scenarios("development"))
    assert result["eligible_development_gaps"] > 0
    assert result["mean_absolute_difference_deg"] >= 0
