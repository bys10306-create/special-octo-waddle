import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from engine.api import app  # noqa: E402

client = TestClient(app)


def test_health_reports_backend():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["device"] in {"cpu", "directml", "cuda"}
    assert isinstance(body["onnx_providers"], list)


def test_scenes_requires_path():
    res = client.post("/api/scenes", json={})
    assert res.status_code == 422


def test_missing_file_returns_404():
    res = client.post("/api/media/info", json={"path": "does/not/exist.mp4"})
    assert res.status_code == 404
