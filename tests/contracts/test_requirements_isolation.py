"""Guard: no runtime, test or CI file may depend on the temporary _requirements/ folder."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCANNED = [
    "frontend/src",
    "frontend/tests",
    "frontend/vite.config.ts",
    "backend/app",
    "backend/tests",
    "backend/migrations",
    "ml",
    "fixtures",
    ".github/workflows",
    "scripts",
]
SKIP_PARTS = {"node_modules", ".venv", "dist", "__pycache__"}
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".json", ".sql", ".yml", ".yaml", ".ps1", ".sh", ".toml", ".css"}


def _files() -> list[Path]:
    found: list[Path] = []
    for entry in SCANNED:
        path = ROOT / entry
        candidates = [path] if path.is_file() else path.rglob("*") if path.exists() else []
        for file in candidates:
            if file.is_file() and file.suffix in SUFFIXES and not SKIP_PARTS & set(file.parts):
                found.append(file)
    return found


def test_no_code_references_requirements_folder() -> None:
    offenders = []
    for file in _files():
        text = file.read_text(encoding="utf-8", errors="ignore")
        # The ESLint rule that *forbids* importing it is the single allowed mention.
        if "_requirements" in text and file.name != "eslint.config.js" and file != Path(__file__):
            offenders.append(str(file.relative_to(ROOT)))
    assert offenders == []
