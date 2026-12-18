"""Seed an isolated browser-test database. Never imported by production."""

import json
import os
from pathlib import Path

from app.core.config import Settings
from tests.p1_support import API, REFERENCE_ANGLES, World, sequence_json


def main():
    settings = Settings(
        environment="test", database_path=Path(os.environ["P4_TEST_DB"]), feature_saved_replay=True
    )
    world = World(settings)
    from tests.p4_replay_access import enable_test_replay

    enable_test_replay(world.app)
    reference = sequence_json(REFERENCE_ANGLES)
    reference["source"] = "APPROVED_RECORDING"
    ref = world.reference(sequence=reference, capture_fps=30)
    sid = world.session(ref)
    attempt = sequence_json(REFERENCE_ANGLES)
    attempt["source"] = "APPROVED_RECORDING"
    response = world.analyse(sid, sequence=attempt)
    assert response.status_code == 200 and response.json()["data"]["status"] == "ANALYSED"
    assert world.client("trainee").post(f"{API}/sessions/{sid}/save").status_code == 200
    replay = world.client("trainee").get(f"{API}/sessions/{sid}/replay").json()["data"]
    Path(os.environ["P4_TEST_ATTESTATION"]).write_text(
        json.dumps([[sid, ref[0], ref[1], replay["binding"]["analysis_id"]]]), encoding="utf-8"
    )
    Path(os.environ["P4_TEST_SEED"]).write_text(json.dumps({"session_id": sid}), encoding="utf-8")


if __name__ == "__main__":
    main()
