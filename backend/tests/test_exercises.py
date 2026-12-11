from __future__ import annotations

from fastapi.testclient import TestClient

from app.contracts.models import ExerciseId


def test_lists_exactly_the_two_supported_exercises(client: TestClient) -> None:
    response = client.get("/api/v1/exercises")
    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["exercise_id"] for item in data] == [e.value for e in ExerciseId]
    assert {item["label"] for item in data} == {"Forward Arm Raise", "Shoulder Abduction"}


def test_catalogue_prescribes_no_targets(client: TestClient) -> None:
    for item in client.get("/api/v1/exercises").json()["data"]:
        assert set(item) == {"exercise_id", "label", "summary"}
        assert not any(char.isdigit() for char in item["summary"])
