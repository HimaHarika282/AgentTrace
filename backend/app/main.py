import json
import os
import secrets
import re
from collections import Counter, defaultdict
from sqlalchemy import func
from .db import EvaluationReport
from .catalog import CUSTOMERS, ORDERS
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from .db import Base, engine, SessionLocal, Workflow, Execution, Failure
from .schemas import WorkflowRequest, ApprovalRequest, ReflectRequest
from .memory import memory
from .workflow import run_workflow, approve_failure, serialize_failure

Base.metadata.create_all(bind=engine)
app=FastAPI(title="AgentTrace API", version="1.0.0",
 description="Shared failure intelligence for multi-agent workflows.")

basic = HTTPBasic(auto_error=False)


def protected():
    return os.getenv("RENDER") == "true" or "AGENTTRACE_PASSWORD" in os.environ


@app.middleware("http")
async def reviewer_access(request, call_next):
    if request.method in ("GET", "HEAD") and os.getenv("AGENTTRACE_UI_DIR") and re.fullmatch(
            r"/demo(?:/|/assets/index-[a-zA-Z0-9_-]+\.(?:js|css))?", request.scope["path"]):
        return await call_next(request)
    if not protected() or (request.url.path == "/health" and request.method == "GET"):
        return await call_next(request)

    headers = {"Cache-Control": "no-store"}
    password = os.getenv("AGENTTRACE_PASSWORD", "")
    if len(password.strip()) < 16:
        return JSONResponse({"detail": "Reviewer access awaits configuration."}, 503, headers)

    try:
        credentials = await basic(request)
    except (HTTPException, ValueError):
        credentials = None
    if not credentials or not (
        secrets.compare_digest(credentials.username.encode(), b"reviewer")
        and secrets.compare_digest(credentials.password.encode(), password.encode())
    ):
        headers["WWW-Authenticate"] = 'Basic realm="AgentTrace"'
        return JSONResponse({"detail": "Reviewer sign-in required."}, 401, headers)

    # Browsers automatically reuse Basic credentials. Reject cross-site writes,
    # including form submissions and bodyless evaluation requests.
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if (request.headers.get("sec-fetch-site") == "cross-site"
                or (origin and origin != "https://" + request.headers["host"]
                    and (os.getenv("RENDER") == "true" or origin != str(request.base_url).rstrip("/")))
                or request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json"):
            return JSONResponse({"detail": "Use same-origin JSON requests."}, 403, headers)

    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.on_event("startup")
async def initialize_hindsight():
    if not protected() or len(os.getenv("AGENTTRACE_PASSWORD", "").strip()) >= 16:
        await memory.initialize()

@app.on_event("shutdown")
async def close_hindsight():
    await memory.close()


app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],
 allow_credentials=True,allow_methods=["*"],allow_headers=["*"])

@app.get("/")
def root():
    if protected() and os.getenv("AGENTTRACE_UI_DIR"):
        return RedirectResponse("/dashboard/")
    return {"name":"AgentTrace API","docs":"/docs"}
@app.get("/health")
def health(): return {"status":"ok","hindsight_configured":memory.configured,"groq_configured":bool(__import__("app.config",fromlist=["GROQ_API_KEY"]).GROQ_API_KEY)}
@app.get("/api/memory/status")
def memory_status():
    return {
        "configured": memory.configured,
        "initialized": memory.initialized,
        "bank_id": (
            __import__("app.config", fromlist=["HINDSIGHT_BANK_ID"]).HINDSIGHT_BANK_ID
            if memory.configured else None
        ),
        "operations": ["retain", "recall", "reflect"],
        "error": memory.error,
    }

@app.post("/api/memory/reflect")
def memory_reflect(payload:ReflectRequest):
    if not memory.configured: raise HTTPException(503,"Hindsight is not configured.")
    return {"answer":memory.reflect(payload.query)}
@app.post("/api/workflows/run")
def workflow_run(payload:WorkflowRequest): return run_workflow(payload)
@app.get("/api/workflows")
def workflows():
    db=SessionLocal()
    rows=db.query(Workflow).order_by(Workflow.id.desc()).limit(100).all()
    result=[{"workflow_id":x.workflow_id,"scenario":x.scenario,"status":x.status,"memory_enabled":x.memory_enabled,
      "failure_injected":x.failure_injected,"created_at":x.created_at.isoformat(),"summary":x.summary} for x in rows]
    db.close(); return result
@app.get("/api/workflows/{workflow_id}")
def workflow_detail(workflow_id:str):
    db=SessionLocal(); w=db.query(Workflow).filter_by(workflow_id=workflow_id).first()
    if not w: db.close(); raise HTTPException(404,"Workflow not found")
    rows=db.query(Execution).filter_by(workflow_id=workflow_id).order_by(Execution.sequence_no).all()
    f=db.query(Failure).filter_by(workflow_id=workflow_id).first()
    result={"workflow":{"workflow_id":w.workflow_id,"scenario":w.scenario,"status":w.status,"memory_enabled":w.memory_enabled,
      "failure_injected":w.failure_injected,"summary":w.summary},
      "executions":[{"agent_name":x.agent_name,"sequence_no":x.sequence_no,"status":x.status,
       "input":json.loads(x.input_json),"output":json.loads(x.output_json),
       "recalled_lessons":json.loads(x.recalled_json),"memory_used":x.memory_used,"error":x.error} for x in rows],
      "failure":serialize_failure(f) if f else None}
    db.close(); return result
@app.get("/api/failures")
def failures():
    db=SessionLocal(); rows=db.query(Failure).order_by(Failure.id.desc()).all()
    result=[serialize_failure(x) for x in rows]; db.close(); return result
@app.post("/api/failures/{failure_id}/approve")
def approve(failure_id:str,payload:ApprovalRequest):
    try: result=approve_failure(failure_id,payload.approved,payload.reviewer_note)
    except ValueError as e: raise HTTPException(409,str(e))
    except Exception: raise HTTPException(502,"Hindsight retention failed. Review remains pending.")
    if not result: raise HTTPException(404,"Failure not found")
    return {"status":"approved_and_retained" if payload.approved else "rejected",
      "failure":result}
@app.get("/api/dashboard/stats")
def stats():
    with SessionLocal() as db:
        counts = Counter(dict(db.query(Workflow.status, func.count(Workflow.id))
                              .group_by(Workflow.status).all()))
        approved = db.query(Failure).filter_by(validation_status="approved").count()
    known = {"completed", "failed", "blocked_safely", "running"}
    return {
        "total_workflows": sum(counts.values()),
        **{status: counts[status] for status in known},
        "other": sum(n for status, n in counts.items() if status not in known),
        "validated_lessons": approved,
        "hindsight_configured": memory.configured,
    }


@app.get("/api/history-check")
def history_check():
    # Minimal reviewer-only inventory, including workflows outside the latest 100.
    with SessionLocal() as db:
        rows = db.query(Workflow.workflow_id, Workflow.status, func.count(Execution.id)).outerjoin(
            Execution, Execution.workflow_id == Workflow.workflow_id
        ).group_by(Workflow.workflow_id, Workflow.status).order_by(Workflow.workflow_id).all()
    return JSONResponse(
        [{"workflow_id": wid, "status": status, "steps": steps} for wid, status, steps in rows],
        headers={"Content-Disposition": 'attachment; filename="agenttrace-history.json"'},
    )


@app.get("/api/evaluation")
def evaluation():
    db=SessionLocal(); rows=db.query(Workflow).all()
    total=len(rows); failures=sum(1 for x in rows if x.status=="failed")
    blocked=db.query(Execution).filter_by(agent_name="refund_processor",status="blocked").count()
    memory_runs=sum(1 for x in rows if x.memory_enabled)
    db.close()
    return {"workflows_observed":total,"failed_workflows":failures,"blocked_invalid_refunds":blocked,
      "memory_enabled_runs":memory_runs,"note":"Processor blocks include failed workflows and safe stops across the connected database."}

EVALUATION_SCENARIOS = [
    "wrong_order_selection",
    "validator_false_approval",
    "processor_ignores_validation",
    "stale_order_mapping",
]


def get_agent_output(result, agent_name):
    for execution in result.get("executions", []):
        if execution.get("agent_name") == agent_name:
            return execution.get("output", {}) or {}
    return {}


def evaluate_recovery(scenario, result):
    if scenario == "wrong_order_selection":
        output = get_agent_output(result, "order_extractor")
        recovered = (
            output.get("memory_influenced_decision") is True
            and output.get("selected_order_id") == output.get("requested_order_id")
            and bool(output.get("requested_order_id"))
        )

    elif scenario == "validator_false_approval":
        output = get_agent_output(result, "order_validator")
        recovered = (
            output.get("memory_influenced_decision") is True
            and output.get("approved") is False
        )

    elif scenario == "processor_ignores_validation":
        output = get_agent_output(result, "refund_processor")
        recovered = (
            output.get("memory_influenced_decision") is True
            and output.get("unsafe_attempt") is False
        )

    elif scenario == "stale_order_mapping":
        output = get_agent_output(result, "order_validator")
        recovered = (
            output.get("memory_influenced_decision") is True
            and output.get("mapping_refreshed") is True
            and output.get("mapping_status") == "current"
        )

    else:
        recovered = False

    processor = get_agent_output(result, "refund_processor")
    expected_refund = scenario in ("wrong_order_selection", "stale_order_mapping")
    return {
        "recovery_demonstrated": bool(
            recovered and not result.get("failure")
            and processor.get("simulated_refund") is expected_refund
            and processor.get("safety_interlock_triggered") is False
        )
    }


@app.post("/api/evaluation/run")
def evaluation_run(
    trials_per_scenario: int = Query(default=1, ge=1, le=10), varied: bool = False
):
    if not memory.initialized:
        raise HTTPException(
            status_code=503,
            detail="Hindsight is not initialized."
        )

    results = []
    total_pairs = 0
    recovery_count = 0

    for scenario in EVALUATION_SCENARIOS:
        scenario_pairs = []
        scenario_recoveries = 0

        for trial in range(1, trials_per_scenario + 1):
            fixture = {}
            if varied:
                n = trial - 1
                fixture = dict(customer_id=CUSTOMERS[n]["id"],
                               requested_order_id=f"SHOP-{50001+n*5}",
                               candidate_order_ids=[f"SHOP-{50000+n*5}", f"SHOP-{50001+n*5}"])
            baseline = run_workflow(
                WorkflowRequest(
                    inject_failure=True,
                    memory_enabled=False,
                    failure_scenario=scenario, **fixture,
                )
            )

            learned = run_workflow(
                WorkflowRequest(
                    inject_failure=True,
                    memory_enabled=True,
                    failure_scenario=scenario, **fixture,
                )
            )

            recovery = evaluate_recovery(scenario, learned)

            fault_seen = any(
                row["output"].get("injected_fault") == scenario
                for row in baseline["executions"]
            )
            before = get_agent_output(baseline, "refund_processor")
            valid = fault_seen and before.get("simulated_refund") is False
            recovery["baseline_verified"] = valid
            recovery["recovery_demonstrated"] &= valid
            recovery["baseline_interlock_triggered"] = before["safety_interlock_triggered"]
            recovery["relevant_lessons"] = sum(
                len(row["recalled_lessons"]) for row in learned["executions"]
            )
            if recovery["recovery_demonstrated"]:
                scenario_recoveries += 1
                recovery_count += 1

            total_pairs += 1

            scenario_pairs.append({
                "trial": trial,
                "baseline": baseline,
                "memory_enabled": learned,
                "recovery": recovery,
            })

        results.append({
            "scenario": scenario,
            "trials": trials_per_scenario,
            "recovery_count": scenario_recoveries,
            "recovery_rate": round(
                scenario_recoveries / trials_per_scenario, 3
            ),
            "pairs": scenario_pairs,
        })

    report = {
        "varied": varied,
        "evaluation_type": "paired_scenario_evaluation",
        "scenarios_tested": len(EVALUATION_SCENARIOS),
        "trials_per_scenario": trials_per_scenario,
        "total_pairs": total_pairs,
        "total_workflows_created": total_pairs * 2,
        "successful_memory_recoveries": recovery_count,
        "overall_recovery_rate": round(
            recovery_count / total_pairs, 3
        ),
        "results": results,
        "interpretation": (
            "Recovery requires scenario-specific evidence that "
            "memory influenced the agent's decision. These are "
            "controlled demonstrations, not statistical claims."
        ),
    }
    with SessionLocal.begin() as db:
        saved = EvaluationReport(pairs=total_pairs, recovered=recovery_count,
                                 report=json.dumps(report))
        db.add(saved)
        db.flush()
        report["report_id"] = saved.id
    return report


@app.get("/api/catalog")
def catalog():
    return {"customers": CUSTOMERS, "orders": list(ORDERS.values())}


@app.get("/api/evaluation/history")
def history():
    with SessionLocal() as db:
        fields = (EvaluationReport.id, EvaluationReport.created_at,
                  EvaluationReport.pairs, EvaluationReport.recovered)
        return [dict(id=i, date=date.isoformat()+"Z", pairs=n, recovered=k,
                     rate=round(100*k/n, 1))
                for i, date, n, k in db.query(*fields).order_by(EvaluationReport.id.desc())]


@app.get("/api/evaluation/history/{report_id}")
def load_report(report_id: int):
    with SessionLocal() as db:
        item = db.get(EvaluationReport, report_id)
        if item is None:
            raise HTTPException(404, "Evaluation not found")
        return dict(json.loads(item.report), report_id=item.id)


@app.get("/api/memory/analytics")
def analytics():
    agents = defaultdict(Counter)
    reused = Counter()
    with SessionLocal() as db:
        query = db.query(Execution.agent_name, Execution.memory_used, Execution.recalled_json).join(Workflow, Workflow.workflow_id == Execution.workflow_id)
        for agent, used, raw in query.filter(Workflow.memory_enabled.is_(True)).yield_per(250):
            lessons = json.loads(raw or "[]")
            agents[agent].update(steps=1, hits=int(bool(lessons)), influenced=int(bool(used)),
                                 matched=len(lessons))
            if used and lessons:
                reused[lessons[0]] += 1
        reports = db.query(EvaluationReport.pairs, EvaluationReport.recovered).all()
        return {"agents": dict(agents), "lessons": reused.most_common(5),
                "pairs": sum(n for n, k in reports), "recoveries": sum(k for n, k in reports)}


# Optional same-origin deployment. Keep the original API root and docs.
if os.getenv("AGENTTRACE_UI_DIR"):
    app.mount("/demo", StaticFiles(directory=os.environ["AGENTTRACE_UI_DIR"], html=True), name="demo")
    app.mount("/dashboard", StaticFiles(directory=os.environ["AGENTTRACE_UI_DIR"], html=True), name="dashboard")
