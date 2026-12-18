from fastapi.testclient import TestClient

from app.db import SessionLocal, Workflow
from app.main import app
from app.schemas import WorkflowRequest
from app.workflow import run_workflow


def test_workflow_outcomes_are_disjoint(monkeypatch):
    client = TestClient(app)
    def counts():
        return client.get("/api/dashboard/stats").json()

    before = counts()
    blocks = client.get("/api/evaluation").json()["blocked_invalid_refunds"]
    failed = run_workflow(WorkflowRequest(memory_enabled=False))
    run_workflow(WorkflowRequest(memory_enabled=False, inject_failure=False))
    run_workflow(WorkflowRequest(memory_enabled=False, inject_failure=False,
                                 candidate_order_ids=[]))
    with SessionLocal.begin() as db:
        db.add(Workflow(workflow_id="inventory-running", status="running"))
        db.add(Workflow(workflow_id="inventory-legacy", status="legacy"))
    after = counts()
    assert after["total_workflows"] == before["total_workflows"] + 5
    for key in ("completed", "blocked_safely", "failed", "running", "other"):
        assert after[key] == before[key] + 1
    assert client.get("/api/evaluation").json()["blocked_invalid_refunds"] == blocks + 2
    inventory = client.get("/api/history-check")
    assert "attachment" in inventory.headers["content-disposition"]
    rows = {x["workflow_id"]: x for x in inventory.json()}
    assert len(rows) == after["total_workflows"]
    assert rows[failed["workflow_id"]]["steps"] == 3
    assert rows["inventory-running"]["steps"] == 0
    assert counts() == after
    monkeypatch.setenv("AGENTTRACE_PASSWORD", "temporary-test-password")
    assert client.get("/api/history-check").status_code == 401
