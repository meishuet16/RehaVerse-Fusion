"""Zenodo 23104965 Animation.m arithmetic, original frames without display smoothing."""

import numpy as np
from scipy.spatial.transform import Rotation

from datasets.uiprmd import KINECT_JOINTS, SAMPLE_RATE_HZ

# Conversion block (the display edge for head differs).
PARENTS = (-1, 0, 1, 2, 3, 4, 2, 6, 7, 8, 2, 10, 11, 12, 0, 14, 15, 16, 0, 18, 19, 20)
ACTIVE_SIDE = {f"s{i:02}": "left" if i in (7, 10) else "right" for i in range(1, 11)}


def nominal_seconds(frames: int):
    return np.arange(frames) / SAMPLE_RATE_HZ


def author_positions(positions, angles):
    """Return sensor-frame points in source units. Column vectors, Rz @ Ry @ Rx."""
    p = np.asarray(positions, dtype=float)
    a = np.asarray(angles, dtype=float)
    if p.ndim != 2 or not len(p) or p.shape[1] != 3 * len(PARENTS) or a.shape != p.shape:
        raise ValueError("expected matching nonempty frame x 66 arrays")
    if not np.isfinite(p).all() or not np.isfinite(a).all():
        raise ValueError("nonfinite input")
    offsets = p.reshape(-1, 22, 3)
    local = Rotation.from_euler("xyz", a.reshape(-1, 3), degrees=True).as_matrix().reshape(-1, 22, 3, 3)
    world = offsets.copy()
    rotations = local.copy()
    for j, parent in enumerate(PARENTS[1:], 1):
        # rot_7 and rot_11 restart from chest in Animation.m.
        basis = local[:, parent] if j in (6, 10) else rotations[:, parent]
        world[:, j] = world[:, parent] + np.einsum("nij,nj->ni", basis, offsets[:, j])
        rotations[:, j] = basis @ local[:, j]
    return world


def arm_excursion(world, side):
    shoulder = KINECT_JOINTS.index(side + "_upper_arm")
    arm = world[:, shoulder + 1] - world[:, shoulder]
    down = world[:, 0] - world[:, 2]
    scale = np.linalg.norm(arm, axis=1) * np.linalg.norm(down, axis=1)
    if not np.all(np.isfinite(scale) & (scale > 0)):
        raise ValueError("undefined arm or torso direction")
    cosine = np.sum(arm * down, axis=1) / scale
    angle = np.rad2deg(np.arccos(np.clip(cosine, -1, 1)))
    lo, hi = np.percentile(angle, [5, 95])
    return hi - lo


def side_agrees(world, subject):
    """Diagnostic only. Never relabel the subject or return a selected excursion."""
    side = ACTIVE_SIDE[subject]
    other = "right" if side == "left" else "left"
    return bool(arm_excursion(world, side) > arm_excursion(world, other))
