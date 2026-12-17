"""Research-only regression tests. No locked evaluation outcomes are used."""

from collections import Counter
from dataclasses import replace

import pytest

from app.replay.angle_inputs import AngleSample
from app.replay.pause_research import ResearchConfig, detect, quality
from app.replay.pause_research_benchmark import summary
from app.replay.pause_research_data import CATEGORIES, generate, scenarios


def test_dataset_split_and_reproducibility():
    assert len(CATEGORIES) == 10
    assert Counter(c.split for c in scenarios("development")) == {"development": 600}
    assert len(list(scenarios("validation"))) == 200
    a, b = generate(1, 12), generate(1, 12)
    assert a == b and a.id != generate(1, 13).id
    assert len(a.truth) == 1
    assert len({c.exercise for c in scenarios("development")}) == 2


def test_quality_uses_original_slots_and_never_upgrades_rejected_data():
    samples = tuple(AngleSample(i, i * 40, (float(i),)) for i in range(60))
    expected = tuple(range(60))
    bad = tuple(replace(s, angles_deg=None) if 10 <= i < 23 else s for i, s in enumerate(samples))
    assert not quality(bad, expected)
    result = detect(bad, expected, (90,))
    assert result.status == "UNAVAILABLE" and result.duration_ms is None
    assert result.reasons == ("QUALITY_REJECTED",)


def test_partial_is_never_a_full_numeric_result():
    case = generate(8, 2)
    result = detect(case.samples, case.expected_ids, case.excursions)
    assert result.status in ("PARTIAL", "UNAVAILABLE")
    assert result.duration_ms is None


def test_strict_and_adaptive_preserve_original_samples():
    case = generate(4, 4)
    original = case.samples
    for adaptive in (False, True):
        result = detect(case.samples, case.expected_ids, case.excursions, adaptive=adaptive)
        assert result.status in ("MEASURED", "ESTIMATED", "PARTIAL", "UNAVAILABLE")
        assert result.duration_ms is None or result.status in ("MEASURED", "ESTIMATED")
    assert case.samples == original
    with pytest.raises(ValueError):
        ResearchConfig(gap_fraction=0.5)
    with pytest.raises(ValueError):
        detect(case.samples, case.expected_ids[::-1], case.excursions)


def test_metrics_do_not_count_abstentions_as_success():
    base = dict(
        numeric=False,
        duration=None,
        truth=400,
        gate=True,
        intentional_reject=False,
        status="PARTIAL",
        error=None,
        localization=None,
        estimated_fraction=0,
        elapsed_ms=1,
    )
    result = summary([base])
    assert result["numeric_coverage"] == 0
    assert result["positive_abstentions"] == 1
    assert result["end_to_end_miss_or_abstain_rate"] == 1
