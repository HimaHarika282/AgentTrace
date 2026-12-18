from fastapi.testclient import TestClient
import pytest

from app import judge
from app.main import app
from app.db import SessionLocal, Workflow, Execution, Failure, EvaluationReport
from app.memory import memory
from app.schemas import WorkflowRequest
from app.workflow import run_workflow, approve_failure, RULES


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("AGENTTRACE_PASSWORD", "test-reviewer-credential")
    monkeypatch.setenv("JUDGE_LIVE_RECALL", "true")
    monkeypatch.setattr(judge, "budget", judge.Budget())
    monkeypatch.setattr(memory, "initialized", True)
    return TestClient(app)


def counts():
    with SessionLocal() as db:
        return [db.query(t).count() for t in (Workflow, Execution, Failure, EvaluationReport)]


def test_private_evidence_never_exported(client, monkeypatch):
    evidence = []
    monkeypatch.setattr(memory, "retain", lambda **kw: None)
    for scenario in RULES:
        incident = run_workflow(WorkflowRequest(memory_enabled=False, failure_scenario=scenario))
        fid = incident["failure"]["failure_id"]
        approve_failure(fid, True, "private reviewer note")
        evidence.append(fid + " " + scenario + " private memory")
    before = counts()
    def recall(*args, **kwargs):
        memory.last_recall.set("ok")
        return evidence
    monkeypatch.setattr(memory, "recall", recall)
    monkeypatch.setattr(memory, "retain", lambda **kw: pytest.fail("unexpected retention"))
    response = client.post("/judge/run", json={"mode": "suite"})
    assert response.status_code == 200
    for value in ["private", "FAIL-", "WF-", "source_ids", "recalled_lessons", "reviewer_note"]:
        assert value not in response.text
    results = response.json()["results"]
    assert len(results) == 4
    assert all(row["recovery"]["recovery_demonstrated"] for row in results)
    assert counts() == before
    assert client.get("/api/workflows").status_code == 401
    assert client.post("/api/evaluation/run", json={}).status_code == 401
    assert client.get("/judge/catalog").status_code == 200


def test_synthetic_only(client, monkeypatch):
    monkeypatch.setattr(memory, "recall", lambda *a, **kw: pytest.fail("unexpected recall"))
    for invalid in [{"query":"arbitrary"}, {"order":"real"}, {"order":"SHOP-99999"},
                    {"amount":0}, {"mode":"retain"}, {"scenario":"unknown"}]:
        assert client.post("/judge/run", json=invalid).status_code == 422
    before = counts()
    for config, expected in [({}, "completed"), ({"different_requester":True}, "blocked_safely"),
                             ({"amount":2500}, "blocked_safely"), ({"order":"SHOP-50003"}, "blocked_safely")]:
        data = dict(order="SHOP-50000", inject_failure=False)
        data.update(config)
        result = client.post("/judge/run", json=data).json()
        assert result["results"][0]["runs"][0]["status"] == expected
    assert counts() == before


def test_judge_limits_and_offline(client, monkeypatch):
    monkeypatch.setattr(memory, "initialized", False)
    assert client.post("/judge/run", json={"mode":"pair"}).status_code == 503
    assert client.post("/judge/run", json={"memory_enabled":False}).status_code == 200
    monkeypatch.setattr(memory, "initialized", True)
    judge.budget.reserve(32)
    assert client.post("/judge/run", json={"mode":"suite"}).status_code == 429
    assert client.post("/judge/run", json={"memory_enabled":False}).status_code == 200
    assert client.post("/judge/run", json={}, headers={"sec-fetch-site":"cross-site"}).status_code == 403
