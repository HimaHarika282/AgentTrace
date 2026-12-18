from fastapi.testclient import TestClient

from app.main import app


def test_public_entry_keeps_reviewer_routes_private(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("AGENTTRACE_UI_DIR", str(tmp_path))
    monkeypatch.setenv("AGENTTRACE_PASSWORD", "temporary-review-password")
    client = TestClient(app, follow_redirects=False)
    response = client.get("/")
    assert response.status_code == 307
    assert response.headers["location"] == "/demo/"
    for path in ["/dashboard/", "/api/dashboard/stats", "/api/workflows",
                 "/api/history-check", "/api/evaluation/history", "/api/memory/status"]:
        assert client.get(path).status_code == 401
    for path in ["/api/workflows/run", "/api/evaluation/run", "/api/memory/reflect",
                 "/api/failures/test/approve"]:
        assert client.post(path, json={}).status_code == 401
    monkeypatch.delenv("AGENTTRACE_PASSWORD")
    assert client.get("/").status_code == 307
    assert client.get("/dashboard/").status_code == 503
