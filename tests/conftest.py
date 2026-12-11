"""Cross-module tests. Run from the repository root with the backend environment:

backend/.venv/Scripts/python -m pytest tests      # Windows
backend/.venv/bin/python -m pytest tests          # macOS / Linux
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
