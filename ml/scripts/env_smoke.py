"""Full-environment smoke check for the P2 research workspace.

Imports the pinned scientific stack, prints actual versions and runs one tiny
NumPy, scikit-learn and PyTorch computation on synthetic numbers. It touches no
dataset and writes nothing. Run from ``ml/``::

    .venv/Scripts/python scripts/env_smoke.py      # Windows
    .venv/bin/python scripts/env_smoke.py          # macOS / Linux

Exit code 0 means every import and computation succeeded on this machine.
"""

from __future__ import annotations

import importlib
import platform
import sys

PACKAGES = ["numpy", "scipy", "pandas", "sklearn", "torch", "matplotlib", "pytest"]


def main() -> int:
    print(f"python {platform.python_version()} ({sys.executable})")
    print(f"platform {platform.platform()} cpu_count={__import__('os').cpu_count()}")
    for name in PACKAGES:
        module = importlib.import_module(name)
        print(f"{name} {module.__version__}")

    import numpy as np
    import torch
    from sklearn.linear_model import Ridge

    rng = np.random.default_rng(0)
    x = rng.normal(size=(20, 3))
    y = x @ np.array([1.0, -2.0, 0.5])
    ridge = Ridge(alpha=1.0).fit(x, y)
    assert ridge.predict(x).shape == (20,)

    torch.manual_seed(0)
    conv = torch.nn.Conv1d(in_channels=3, out_channels=4, kernel_size=3)
    out = conv(torch.zeros(2, 3, 128))
    assert tuple(out.shape) == (2, 4, 126)

    print(f"torch cuda_available={torch.cuda.is_available()} threads={torch.get_num_threads()}")
    print("smoke: numpy/sklearn ridge fit and torch conv1d forward OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
