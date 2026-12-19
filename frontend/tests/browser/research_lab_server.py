"""Isolated test server for verify_research_lab.py. Run from backend/ only."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import uvicorn
from app.auth.seed import seed
from app.core.config import Settings
from app.main import create_app

settings = Settings(environment="test", database_path=sys.argv[1], log_level="WARNING")
seed(settings, os.environ["P2_TEST_PASSWORD"])
app = create_app(settings)

if sys.argv[3] == "synthetic":
    from app.benchmark.repository import BenchmarkRepository
    from app.benchmark.router import get_benchmark_repository

    sys.path.insert(0, "tests")
    from benchmark_fixtures import uiprmd_manifest, write_index, write_run

    folder = Path(sys.argv[1]).parent / "synthetic"
    runs = []
    for model, a, b, c, d in [
        ("majority_class", 20, 0, 20, 0),
        ("cnn1d", 12, 8, 6, 14),
        ("logreg", 16, 4, 4, 16),
    ]:
        f = a / (2 * a + b + c) + d / (2 * d + c + b)
        fields = dict(confusion_00=a, confusion_01=b, confusion_10=c, confusion_11=d)
        # Arbitrary display intervals for UI checks only. No statistical inference.
        for key, val in [("macro_f1", f), ("recall_correct", a / 20), ("recall_suboptimal", d / 20)]:
            fields.update({key: val, key + "_lower": max(0, val - 0.12), key + "_upper": min(1, val + 0.12)})
        runs.append(write_run(folder, uiprmd_manifest("synthetic_demo/" + model, metrics=fields)))
    write_index(folder, runs)
    app.dependency_overrides[get_benchmark_repository] = lambda: BenchmarkRepository(folder)
uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[2]), log_level="error")
