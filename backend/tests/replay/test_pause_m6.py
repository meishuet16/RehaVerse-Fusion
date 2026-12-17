from dataclasses import replace

import pytest

from app.replay import pause_m6 as m
from app.replay.pause_m6_data import generate


def case(category, offset=3):
    return generate(category * 32 + offset, 990000)[0]


def run(c, **kwargs):
    return m.detect(c.samples, c.expected_ids, c.excursions, k=4, gate=True, **kwargs)


def test_observed_is_independent(monkeypatch):
    c = case(2, 0)
    samples = list(c.samples)
    i = len(samples) // 2
    samples[i] = replace(samples[i], angles_deg=None)
    c = replace(c, samples=tuple(samples))
    first = run(c)
    assert first.estimated_ids and first.observed
    original = m.rebuild

    def perturb(slots, k):
        out, est = original(slots, k)
        out[i] = replace(out[i], angles_deg=(150.0, 150.0))
        return out, est

    monkeypatch.setattr(m, "rebuild", perturb)
    second = run(c)
    assert first.observed == second.observed
    assert first.inferred != second.inferred
    assert all(not h.start_ms <= samples[i].t_ms <= h.end_ms for h in second.observed)


def test_identical_observations_different_truth():
    c = next(c for i in range(32) if len((c := case(7, i)).truth) == 2)
    assert len(c.truth) == 2
    full = replace(c, truth=((c.truth[0][0], c.truth[1][1]),))
    assert c.truth != full.truth and run(c) == run(full)
    assert run(c).status != "MEASURED"


@pytest.mark.parametrize("category", [9, 10])
def test_edge_gaps(category):
    r = run(case(category))
    assert r.duration_ms is None and r.gaps and not r.estimated_ids
    assert r.status == "PARTIAL" and r.longest_observed_ms >= 300


def test_guardrails():
    c = case(2, 0)
    assert m.detect(c.samples, c.expected_ids, c.excursions, gate=False, k=4).status == "UNAVAILABLE"
    assert run(case(12)).status == "UNAVAILABLE"
    with pytest.raises(ValueError):
        run(replace(c, expected_ids=c.expected_ids[::-1]))
    assert m.gap_limit(c.samples[:3], 1, 2, 4) is None


@pytest.mark.parametrize("fps_index", [0, 1, 2, 3])
def test_cadence(fps_index):
    c = case(2, fps_index)
    mid = len(c.samples) // 2
    limit = m.gap_limit(c.samples, mid, mid + 1, 4)
    assert 100 <= limit <= 250
    assert abs(limit - min(250, 4000 / (15, 20, 30, 40)[fps_index])) < 5
