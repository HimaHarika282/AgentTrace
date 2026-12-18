"""Stateless public trials. Never serialize a reviewer trace or provider response."""
from collections import deque
import os
from threading import BoundedSemaphore, Lock
from time import monotonic
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .catalog import CUSTOMERS, ORDERS
from .investigator import SCENARIO_DETAILS
from .memory import memory
from .schemas import FailureScenario, WorkflowRequest
from .scoring import score_pair
from .workflow import RULES, run_workflow

router = APIRouter(prefix="/judge")
slots = BoundedSemaphore(2)


class Trial(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    mode: Literal["single", "pair", "suite"] = "single"
    scenario: FailureScenario = "processor_ignores_validation"
    memory_enabled: bool = True
    inject_failure: bool = True
    order: str | None = Field(default=None, pattern=r"^SHOP-[0-9]{5}$")
    different_requester: bool = False
    amount: int | None = Field(default=None, ge=1, le=100000)


class Budget:
    """Shared rolling limits for the single-process demo deployment."""
    def __init__(self):
        self.lock = Lock()
        self.requests = deque()
        self.recalls = deque()

    def reserve(self, calls):
        with self.lock:
            now = monotonic()
            for queue, period in [(self.requests, 60), (self.recalls, 86400)]:
                while queue and queue[0] <= now - period:
                    queue.popleft()
            if len(self.requests) >= 60:
                raise HTTPException(429, "Trial limit reached. Try again in a minute.")
            self.requests.append(now)
            if calls and (len(self.recalls) + calls > 120 or
                          sum(t > now - 3600 for t in self.recalls) + calls > 32):
                raise HTTPException(429, "Live recall limit reached. Use memory off or try the guided comparison.")
            self.recalls.extend([now] * calls)


budget = Budget()


@router.get("/catalog")
def judge_catalog():
    return {"customers": CUSTOMERS, "orders": list(ORDERS.values())}


def fixture(trial):
    if trial.mode == "suite":
        return {}
    if not trial.order:
        if trial.different_requester or trial.amount is not None:
            raise HTTPException(422, "Select a catalog order first.")
        return {}
    order = ORDERS.get(trial.order)
    if not order:
        raise HTTPException(422, "Unknown synthetic order.")
    owner = order["owner"]
    customer = next(c["id"] for c in CUSTOMERS if c["id"] != owner) if trial.different_requester else owner
    other = next(o["id"] for o in ORDERS.values() if o["owner"] == owner and o["id"] != trial.order)
    return dict(customer_id=customer, requested_order_id=trial.order,
                candidate_order_ids=[other, trial.order], refund_amount=trial.amount)


def public_result(result, scenario, enabled):
    steps = []
    for row in result["executions"]:
        out = row["output"]
        info = out["decision_context"]
        # Explicit allowlist. Inputs, recalled text, source IDs and errors stay private.
        fields = ("selected_order_id", "requested_order_id", "approved",
                  "mapping_status", "mapping_refreshed", "unsafe_attempt",
                  "simulated_refund", "safety_interlock_triggered", "injected_fault")
        clean = {key: out[key] for key in fields if key in out}
        clean["decision_context"] = {key: info[key] for key in (
            "condition_met", "action", "without_memory", "elapsed_ms", "retrieved", "recall_status"
        ) if key in info}
        steps.append(dict(agent_name=row["agent_name"], status=row["status"],
                          memory_used=row["memory_used"], output=clean,
                          matched=len(row["recalled_lessons"])))
    details = SCENARIO_DETAILS[scenario]
    order = result["executions"][0]["input"].get("order")
    return dict(status=result["status"], memory=enabled, steps=steps,
                issues=order["issues"] if order else [],
                cause=details["root_cause"] if result["failure"] else None,
                rule=details["lesson"] if any(x["memory_used"] for x in steps) else None)


@router.post("/run")
def judge_run(trial: Trial):
    options = fixture(trial)
    single = trial.mode == "single"
    scenarios = list(RULES) if trial.mode == "suite" else [trial.scenario]
    inject = trial.inject_failure if single else True
    calls = len(scenarios) if inject and (not single or trial.memory_enabled) else 0
    if calls and (os.getenv("JUDGE_LIVE_RECALL", "true").lower() != "true" or not memory.initialized):
        raise HTTPException(503, "Live recall is unavailable. Try a single run with memory off.")
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Two trials are in progress. Please retry shortly.")
    try:
        budget.reserve(calls)
        results = []
        for scenario in scenarios:
            runs = []
            for enabled in ([trial.memory_enabled] if single else [False, True]):
                request = WorkflowRequest(failure_scenario=scenario, memory_enabled=enabled,
                                          inject_failure=inject, **options)
                runs.append(run_workflow(request, preview=True))
            score = None if single else score_pair(scenario, *runs)
            results.append(dict(scenario=scenario, recovery=score, runs=[
                public_result(run, scenario, trial.memory_enabled if single else i == 1)
                for i, run in enumerate(runs)]))
        return {"results": results}
    finally:
        slots.release()
