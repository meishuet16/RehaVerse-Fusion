"""Read pinned archives in place. Print only aggregate m07 diagnostics."""

import hashlib
import io
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data_workspace import data_root, raw_dir, sha256_file
from datasets.kinect_m07 import PARENTS, author_positions, side_agrees
from datasets.uiprmd import FILE_RE
from scripts.audit_m07 import ARCHIVES


def episodes(source):
    for label, (folder, digest) in enumerate(ARCHIVES.items()):
        path = source / f"{folder}.zip"
        if sha256_file(path) != digest:
            raise ValueError("archive digest mismatch")
        with ZipFile(path) as archive:
            if archive.testzip() is not None:
                raise ValueError("bad archive CRC")
            suffix = "_inc" if label else ""
            for subject in range(1, 11):
                for episode in range(1, 11):
                    key = f"m07_s{subject:02}_e{episode:02}"
                    name = f"{key}_positions{suffix}.txt"
                    angle = f"{key}_angles{suffix}.txt"
                    p = archive.read(f"{folder}/Kinect/Positions/{name}")
                    a = archive.read(f"{folder}/Kinect/Angles/{angle}")
                    yield name, p, a


def audit(source, plot=None):
    fingerprint = hashlib.sha256()
    disagreements = [0, 0]
    frames = 0
    lengths = []
    error = 0.0
    seen = set()
    for name, p, a in episodes(source):
        match = FILE_RE.fullmatch(name)
        if not match or name in seen:
            raise ValueError("duplicate or invalid episode")
        seen.add(name)
        for blob in (name.encode(), p, a):
            fingerprint.update(hashlib.sha256(blob).digest())
        pos, ang = (np.loadtxt(io.BytesIO(b), delimiter=",", ndmin=2) for b in (p, a))
        world = author_positions(pos, ang)
        frames += len(world)
        distance = np.linalg.norm(world[:, 1:] - world[:, PARENTS[1:]], axis=2)
        original = np.linalg.norm(pos.reshape(-1, 22, 3)[:, 1:], axis=2)
        error = max(error, float(np.max(abs(distance - original))))
        lengths.extend(distance[:, [7, 11]].ravel())
        label = int(bool(match["inc"]))
        disagreements[label] += int(not side_agrees(world, "s" + match["subject"]))
        if plot and len(seen) == 1:
            preview(world, plot)
    print(len(seen), frames, fingerprint.hexdigest())
    print(
        "side disagreements by label",
        disagreements,
        "max length error",
        error,
        "median upper arm in source units",
        np.median(lengths),
    )


def preview(world, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(7, 4))
    for ax, frame in zip(axes, world[[0, len(world) // 2, -1]], strict=True):
        for child, parent in enumerate(PARENTS[1:], 1):
            ax.plot(*frame[[parent, child], :2].T, ".-", color="teal")
        ax.set_aspect("equal")
        ax.axis("off")
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    root = data_root()
    audit(raw_dir("uiprmd", root), root / "m07-local.png" if "--preview" in sys.argv else None)
