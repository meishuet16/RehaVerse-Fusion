"""Synthetic Es1 and author-convention checks."""

import numpy as np
import pytest
from openpyxl import Workbook

from datasets.kimore_source import HEADERS, inspect_es1, read_pair
from datasets.kinect_m07 import ACTIVE_SIDE, author_positions, nominal_seconds, side_agrees
from datasets.uiprmd import KINECT_JOINTS


def pair(folder, token, clock="1,\n\n2,\n"):
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"JointPosition{token}.csv"
    t = folder / f"TimeStamp{token}.csv"
    line = "1,2,3,2," * 25
    p.write_text(line + "\n\n" + line + "\n")
    t.write_text(clock)
    return p, t


def subject(root, key, identity, score):
    folder = root / "CG" / "group" / key / "Es1"
    (folder / "Label").mkdir(parents=True)
    book = Workbook()
    book.active.title = "Foglio1"
    book.active.append(HEADERS)
    book.active.append([identity, score])
    book.save(folder / "Label" / f"ClinicalAssessment_{key}.xlsx")
    pair(folder / "Raw", "a")
    return folder / "Raw"


def test_repeat_before_parse_and_conflicting_workbook(tmp_path):
    raw = subject(tmp_path, "a", "a", 1)
    pair(raw, "b", "1,\n\n1,\n")
    subject(tmp_path, "b", "b", 2)
    subject(tmp_path, "c", "b", 3)
    assert inspect_es1(tmp_path)["first_outcome"] == {
        "AMBIGUOUS_JOIN": 2,
        "LABEL_PATH_CONFLICT": 1,
        "CONFLICTING_LABEL": 1,
    }


@pytest.mark.parametrize("clock", ["1,\n2,\n", "2,\n\n1,\n", "nan,\n\n2,\n"])
def test_clock(tmp_path, clock):
    with pytest.raises(ValueError):
        read_pair(*pair(tmp_path, "a", clock))


def test_candidate_and_channel_order(tmp_path):
    raw = subject(tmp_path, "a", "a", 2)
    assert inspect_es1(tmp_path)["first_outcome"] == {"structural_candidate": 1}
    xyz, state, ticks = read_pair(*pair(raw, "b"))
    np.testing.assert_equal(xyz[0, 24], [1, 2, 3])
    np.testing.assert_equal(ticks, [1, 2])
    assert state.shape == (2, 25)


def test_rotation_order_chest_restart_and_indices():
    p = np.zeros((1, 22, 3))
    p[0, 0] = [1, 2, 3]
    p[0, 1] = [0, 1, 0]
    p[0, 6:9, 0] = 1
    a = np.zeros_like(p)
    a[0, 0] = [90, 90, 0]
    a[0, 7, 2] = 90
    before = p.copy()
    w = author_positions(p.reshape(1, 66), a.reshape(1, 66))
    np.testing.assert_allclose(w[0, [0, 1, 7, 8]], [[1, 2, 3], [2, 2, 3], [4, 2, 3], [4, 3, 3]], atol=1e-10)
    np.testing.assert_equal(p, before)
    assert KINECT_JOINTS[11:13] == ("right_upper_arm", "right_forearm")
    assert nominal_seconds(31)[-1] == 1


def test_side_disagreement_never_changes_mapping():
    w = np.zeros((10, 22, 3))
    w[:, 2, 1] = 1
    w[:, [8, 12], 1] = -1
    w[5:, 8, 1] = 1
    assert side_agrees(w, "s07") and side_agrees(w, "s10")
    assert not side_agrees(w, "s01")
    assert ACTIVE_SIDE["s01"] == "right"


@pytest.mark.parametrize("bad", [np.zeros((2, 63)), np.full((2, 66), np.inf), np.full((2, 66), np.nan)])
def test_invalid_input(bad):
    valid = np.zeros((2, 66))
    with pytest.raises(ValueError):
        author_positions(bad, valid)
    with pytest.raises(ValueError):
        author_positions(valid, bad)
