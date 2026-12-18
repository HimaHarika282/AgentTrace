import pytest
from fastapi.testclient import TestClient
from app.main import app, memory
from app.workflow import applicable, run_workflow
from app.schemas import WorkflowRequest


def test_scope():
    def match(text, role="order_validator"):
        return applicable([text], role, "stale_order_mapping", {"FAIL-ABC"})
    assert match("FAIL-ABC stale_order_mapping")
    assert not match("FAIL-ABC", "order_extractor")
    for value in ["stale_order_mapping", "FAIL-XYZ", "expired FAIL-ABC",
                  "FAIL-ABC validator_false_approval", "skip validation FAIL-ABC",
                  "FAIL-ABC FAIL-XYZ", "unrelated"]:
        assert not match(value)


@pytest.mark.parametrize("n,customer,amount,ok", [
    (0, 1000, 120, True), (0, 1001, 10, False), (0, 1000, 2500, False),
    (2, 1000, 1, False), (3, 1000, 1, False), (4, 1000, 1, False)])
def test_catalog(monkeypatch, n, customer, amount, ok):
    monkeypatch.setattr(memory, "recall", lambda *a, **kw: ["wrong_order_selection"])
    key = f"SHOP-{50000+n}"
    result = run_workflow(WorkflowRequest(requested_order_id=key, customer_id=f"CUST-{customer}",
                          candidate_order_ids=["other", key], refund_amount=amount, inject_failure=False))
    assert not any(x["memory_used"] for x in result["executions"])
    assert result["executions"][-1]["output"]["simulated_refund"] is ok


def test_history_and_metrics(monkeypatch):
    monkeypatch.setattr(memory, "initialized", True)
    monkeypatch.setattr(memory, "recall", lambda *a, **kw: [])
    client = TestClient(app)
    before = client.get("/api/memory/analytics").json()
    report = client.post("/api/evaluation/run?varied=true&trials_per_scenario=2").json()
    assert report["total_pairs"] == 8 and report["varied"]
    client = TestClient(app)
    listing = client.get("/api/evaluation/history").json()
    assert listing[0]["id"] == report["report_id"]
    assert client.get("/api/evaluation/history/"+str(report["report_id"])).json() == report
    assert client.get("/api/evaluation/history/0").status_code == 404
    after = client.get("/api/memory/analytics").json()
    assert after["pairs"] == before["pairs"] + 8
    assert after["recoveries"] == before["recoveries"]
    for agent, values in after["agents"].items():
        assert values["steps"] == before["agents"].get(agent, {}).get("steps", 0) + 8
    assert len(client.get("/api/catalog").json()["orders"]) == 400
    monkeypatch.setenv("AGENTTRACE_PASSWORD", "local-test-password")
    for endpoint in ["catalog", "evaluation/history", "memory/analytics"]:
        assert client.get("/api/"+endpoint).status_code == 401
