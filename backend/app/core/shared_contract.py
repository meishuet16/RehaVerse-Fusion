"""Loads the confirmed shared contract v1 models for the running backend. Owner: P1.

The canonical source lives outside the backend package, in ``contracts/shared/v1/models.py``.
It is loaded by path so ``uvicorn app.main:app`` works from ``backend/`` without copying it.
"""

from __future__ import annotations

import importlib.util
import sys
from types import ModuleType

from app.core.config import BACKEND_DIR

_PATH = BACKEND_DIR.parent / "contracts" / "shared" / "v1" / "models.py"
_NAME = "rehaverse_shared_contract_v1"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(_NAME, _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[_NAME] = module
    spec.loader.exec_module(module)
    return module


shared = sys.modules.get(_NAME) or _load()
