from app.workflow import run_workflow
from app.schemas import WorkflowRequest

def test_invalid_order_never_reaches_refund():
    result=run_workflow(WorkflowRequest(inject_failure=True,memory_enabled=False))
    assert result["status"]=="failed"
    assert result["executions"][1]["output"]["approved"] is False
    assert result["executions"][2]["output"]["simulated_refund"] is False

def test_clean_workflow_completes():
    result=run_workflow(WorkflowRequest(inject_failure=False,memory_enabled=False))
    assert result["status"]=="completed"
    assert result["executions"][2]["output"]["simulated_refund"] is True

from fastapi.testclient import TestClient
from app.main import app, memory, EVALUATION_SCENARIOS
import pytest

client = TestClient(app)


@pytest.mark.parametrize("recall", [False, True])
def test_pairs(monkeypatch, recall):
    evidence = []
    if recall:
        from app.workflow import approve_failure
        monkeypatch.setattr(memory, "retain", lambda **kwargs: None)
        for scenario in EVALUATION_SCENARIOS:
            incident = run_workflow(WorkflowRequest(failure_scenario=scenario, memory_enabled=False))
            evidence.append(incident["failure"]["failure_id"] + " " + scenario)
            approve_failure(incident["failure"]["failure_id"], True, "Verified test fixture")
    monkeypatch.setattr(memory, "initialized", True)
    monkeypatch.setattr(memory, "recall", lambda *args, **kw: evidence)
    report = client.post("/api/evaluation/run?trials_per_scenario=2").json()
    assert report["total_pairs"] == 8
    assert report["successful_memory_recoveries"] == (8 if recall else 0)
    for item in report["results"]:
        for pair in item["pairs"]:
            assert pair["recovery"]["baseline_verified"]
            assert pair["baseline"]["status"] == "failed"
            learned = pair["memory_enabled"]
            assert client.get("/api/workflows/" + learned["workflow_id"]).json()["workflow"]["scenario"] == item["scenario"]
            if recall:
                assert learned["status"] in ("completed", "blocked_safely")


def test_review(monkeypatch):
    def review(approved):
        return client.post("/api/failures/" + fid + "/approve",
                           json={"approved": approved, "reviewer_note": "Verified trace"})
    fid = run_workflow(WorkflowRequest(memory_enabled=False))["failure"]["failure_id"]
    assert review(True).status_code == 502
    assert review(False).json()["status"] == "rejected"
    fid = run_workflow(WorkflowRequest(memory_enabled=False))["failure"]["failure_id"]
    calls = []
    monkeypatch.setattr(memory, "retain", lambda **kwargs: calls.append(kwargs))
    assert review(True).json()["failure"]["hindsight_retained"]
    assert review(True).status_code == 200
    assert review(False).status_code == 409
    assert len(calls) == 1


def test_inputs():
    assert client.post("/api/evaluation/run").status_code == 503
    assert client.post("/api/evaluation/run?trials_per_scenario=11").status_code == 422
    result = run_workflow(WorkflowRequest(requested_order_id="", candidate_order_ids=[""],
                                          memory_enabled=False, inject_failure=False))
    assert result["status"] == "blocked_safely"
