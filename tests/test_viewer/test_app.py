from fastapi.testclient import TestClient

from code.viewer.app import app


def test_index_renders_with_real_sessions():
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    assert "Sessions" in r.text


def test_registry_renders():
    client = TestClient(app)
    r = client.get("/registry")
    assert r.status_code == 200
    assert "Registry" in r.text


def test_session_detail_renders_when_session_exists():
    """If any session JSON exists on disk, detail route should 200 for it."""
    from pathlib import Path

    sessions = list(Path("data/sessions").glob("*.json"))
    if not sessions:
        import pytest

        pytest.skip("no sessions on disk")
    sid = sessions[0].stem
    r = TestClient(app).get(f"/session/{sid}")
    assert r.status_code == 200
