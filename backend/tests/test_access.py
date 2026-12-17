from fastapi.testclient import TestClient
from app.main import app


def test_render_access(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    client = TestClient(app, base_url="https://example.test")
    assert client.get("/health").status_code == 200
    for password in ("", "short"):
        monkeypatch.setenv("AGENTTRACE_PASSWORD", password)
        assert client.get("/api/workflows").status_code == 503
    password = "test-only-password"
    monkeypatch.setenv("AGENTTRACE_PASSWORD", password)
    for path in ("/", "/dashboard/", "/docs", "/openapi.json", "/api/failures", "/api/memory/status"):
        assert client.get(path).status_code == 401
    assert client.post("/api/evaluation/run").status_code == 401
    assert client.get("/api/workflows", auth=("reviewer", "bad")).status_code == 401
    client.auth = ("reviewer", password)
    response = client.get("/api/workflows")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    path = "/api/workflows/run"
    assert client.post(path).status_code == 403
    assert client.post(path, json={}, headers={"Origin": "https://other.test"}).status_code == 403
    assert client.post(path, json={"inject_failure": False, "memory_enabled": False},
                       headers={"Origin": "https://example.test"}).status_code == 200
