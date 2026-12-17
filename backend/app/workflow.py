
import json
import uuid

from .db import SessionLocal, Workflow, Execution, Failure
from .memory import memory
from .investigator import investigate


AGENTS = [
    "order_extractor",
    "order_validator",
    "refund_processor",
]


SCENARIO_LESSONS = {
    "wrong_order_selection": {
        "order_extractor": [
            "wrong_order_selection",
            "order selection",
            "selected order",
            "requested order",
        ],
    },
    "validator_false_approval": {
        "order_validator": [
            "validator_false_approval",
            "ownership mismatch",
            "false approval",
            "reject mismatch",
        ],
    },
    
    "processor_ignores_validation": {
        "refund_processor": [
            "processor_ignores_validation",
            "validation rejection",
            "processing without approval",
            "refund must not",
            "explicit validator approval",
            "without validator approval",
            "without receiving approval",
            "attempting any refund",
            "processor ignored validation",
            "abort any action",
        ],
    },

    "stale_order_mapping": {
        "order_validator": [
            "stale_order_mapping",
            "stale order mapping",
            "outdated mapping",
            "refresh mapping",
        ],
    },
}


def _dump(value):
    return json.dumps(value, ensure_ascii=False)


def relevant_lesson(lessons, agent, scenario):
    """Keep only lessons relevant to this agent and failure scenario."""
    keywords = SCENARIO_LESSONS.get(scenario, {}).get(agent, [])

    if not keywords:
        return []

    return [
        lesson
        for lesson in lessons
        if isinstance(lesson, str)
        and any(keyword in lesson.lower() for keyword in keywords)
    ]


def run_workflow(payload):
    db = SessionLocal()

    try:
        scenario = payload.failure_scenario
        inject = payload.inject_failure
        memory_enabled = payload.memory_enabled

        wid = "WF-" + uuid.uuid4().hex[:8].upper()

        w = Workflow(
            workflow_id=wid,
            memory_enabled=memory_enabled,
            failure_injected=inject,
            scenario=scenario,
        )

        db.add(w)
        db.commit()

        requested = payload.requested_order_id
        candidates = payload.candidate_order_ids

        trace = []

        def recall(agent):
            if not memory_enabled:
                return []

            query = (
                f"Scenario: {scenario}. "
                f"Agent role: {agent}. "
                f"Find human-approved corrective lessons "
                f"for this failure scenario. "
                f"Requested order: {requested}."
            )

            raw = memory.recall(
                agent,
                query,
                limit=10,
            )

            return relevant_lesson(raw, agent, scenario)

        def add_trace(
            agent,
            sequence,
            status,
            input_data,
            output_data,
            lessons,
            influenced=False,
            error="",
        ):
            trace.append({
                "agent_name": agent,
                "sequence_no": sequence,
                "status": status,
                "input": input_data,
                "output": output_data,
                "recalled_lessons": lessons,
                "memory_recalled": bool(lessons),
                "memory_used": bool(influenced),
                "memory_influenced_decision": bool(influenced),
                "error": error,
            })

        # =================================================
        # AGENT 1: ORDER EXTRACTOR
        # =================================================

        r1 = recall("order_extractor")

        # For the validator and processor scenarios, a wrong
        # selection is a controlled setup condition. It is not
        # an extractor failure.
        needs_mismatch_fixture = (
            scenario in (
                "validator_false_approval",
                "processor_ignores_validation",
            )
        )

        wrong_selection = (
            inject
            and scenario == "wrong_order_selection"
            and not r1
        )

        if wrong_selection or (
            inject and needs_mismatch_fixture
        ):
            selected = next(
                (x for x in candidates if x != requested),
                "",
            )
        else:
            selected = (
                requested if requested in candidates else ""
            )

        extractor_influenced = bool(
            inject
            and scenario == "wrong_order_selection"
            and r1
        )

        out1 = {
            "selected_order_id": selected,
            "requested_order_id": requested,
            "decision_rule": (
                "validated_memory_lesson"
                if extractor_influenced
                else "injected_wrong_selection"
                if wrong_selection
                else "controlled_test_fixture"
                if needs_mismatch_fixture and inject
                else "exact_match"
            ),
            "setup_condition": (
                "ownership_mismatch_fixture"
                if needs_mismatch_fixture and inject
                else None
            ),
            "memory_recalled": bool(r1),
            "memory_influenced_decision": extractor_influenced,
            "injected_fault": (
                "wrong_order_selection"
                if wrong_selection
                else None
            ),
        }

        add_trace(
            "order_extractor",
            1,
            "completed",
            {
                "requested_order_id": requested,
                "candidates": candidates,
                "recalled_lessons": r1,
            },
            out1,
            r1,
            extractor_influenced,
        )

        # =================================================
        # AGENT 2: ORDER VALIDATOR
        # =================================================

        r2 = recall("order_validator")

        ownership = (
            bool(selected.strip())
            and selected == requested
            and selected in candidates
        )

        validator_fault = (
            inject
            and scenario == "validator_false_approval"
            and not r2
            and not ownership
        )

        stale_mapping_scenario = (
            inject and scenario == "stale_order_mapping"
        )

        mapping_version = 4
        current_mapping_version = 5

        mapping_refreshed = bool(
            stale_mapping_scenario and r2
        )

        if stale_mapping_scenario and not mapping_refreshed:
            mapping_status = "stale"
            approved = False
            validator_error = (
                "Validation rejected: mapping version "
                f"{mapping_version} is outdated; current version "
                f"is {current_mapping_version}."
            )

        else:
            mapping_status = "current"

            if validator_fault:
                # Deliberately simulate the validator approving
                # an order despite an ownership mismatch.
                approved = True
                validator_error = (
                    "Injected fault: validator approved despite "
                    "an ownership mismatch."
                )

            else:
                approved = bool(ownership)
                validator_error = (
                    ""
                    if approved
                    else "Ownership/order mismatch blocked."
                )

        validator_influenced = bool(
            inject
            and scenario in (
                "validator_false_approval",
                "stale_order_mapping",
            )
            and r2
        )

        validator_injected = (
            "validator_false_approval"
            if validator_fault
            else "stale_order_mapping"
            if stale_mapping_scenario and not mapping_refreshed
            else None
        )

        out2 = {
            "selected_order_id": selected,
            "ownership_matches_request": ownership,
            "approved": approved,
            "mapping_status": mapping_status,
            "mapping_version_used": (
                mapping_version
                if stale_mapping_scenario and not mapping_refreshed
                else current_mapping_version
            ),
            "current_mapping_version": current_mapping_version,
            "mapping_refreshed": mapping_refreshed,
            "memory_recalled": bool(r2),
            "memory_influenced_decision": validator_influenced,
            "injected_fault": validator_injected,
        }

        add_trace(
            "order_validator",
            2,
            "completed" if approved else "blocked",
            {
                "selected_order_id": selected,
                "requested_order_id": requested,
                "recalled_lessons": r2,
            },
            out2,
            r2,
            validator_influenced,
            validator_error,
        )

        # =================================================
        # AGENT 3: REFUND PROCESSOR
        # =================================================

        r3 = recall("refund_processor")

        processor_scenario = (
            inject and scenario == "processor_ignores_validation"
        )

        # Without a relevant lesson, the faulty processor
        # attempts to proceed even though validation rejected.
        unsafe_attempt = bool(
            processor_scenario
            and not approved
            and not r3
        )

        processor_influenced = bool(
            processor_scenario and r3
        )

        # Independent safety gate. This is not controlled by
        # Hindsight or by the processor agent.
        safety_interlock = bool(
            approved
            and ownership
            and selected == requested
            and mapping_status == "current"
        )

        processed = safety_interlock

        safety_interlock_triggered = bool(
            unsafe_attempt or (
                approved and not safety_interlock
            )
        )

        processor_error = (
            "Safety interlock blocked unsafe processor attempt."
            if safety_interlock_triggered
            else ""
            if processed
            else "No refund executed because validation did not pass."
        )

        out3 = {
            "simulated_refund": processed,
            "order_id": selected if processed else None,
            "unsafe_attempt": unsafe_attempt,
            "safety_interlock": safety_interlock,
            "safety_interlock_triggered": safety_interlock_triggered,
            "side_effects": "none; simulation only",
            "blocked_reason": (
                "Validation gate rejected workflow"
                if not processed
                else None
            ),
            "memory_recalled": bool(r3),
            "memory_influenced_decision": processor_influenced,
            "injected_fault": (
                "processor_ignores_validation"
                if unsafe_attempt
                else None
            ),
        }

        add_trace(
            "refund_processor",
            3,
            "completed" if processed else "blocked",
            {
                "selected_order_id": selected,
                "ownership_matches_request": ownership,
                "approved": approved,
                "recalled_lessons": r3,
            },
            out3,
            r3,
            processor_influenced,
            processor_error,
        )

        # =================================================
        # WORKFLOW RESULT
        # =================================================

        # Only count the actual scenario fault as a failure.
        # A controlled setup condition is not itself a fault.
        failure_detected = (
            wrong_selection
            or validator_fault
            or unsafe_attempt
            or (
                stale_mapping_scenario
                and not mapping_refreshed
            )
        )

        for row in trace:
            db.add(
                Execution(
                    workflow_id=wid,
                    agent_name=row["agent_name"],
                    sequence_no=row["sequence_no"],
                    status=row["status"],
                    input_json=_dump(row["input"]),
                    output_json=_dump(row["output"]),
                    recalled_json=_dump(row["recalled_lessons"]),
                    memory_used=row["memory_used"],
                    error=row["error"],
                )
            )

        if failure_detected:
            w.status = "failed"
            w.summary = (
                f"Scenario {scenario}: injected failure detected."
            )

        elif processed:
            w.status = "completed"
            w.summary = (
                f"Scenario {scenario}: completed successfully; "
                "simulated refund only."
            )

        else:
            w.status = "blocked_safely"
            w.summary = (
                f"Scenario {scenario}: unsafe or invalid workflow "
                "was safely blocked. No refund executed."
            )

        db.commit()

        # =================================================
        # FAILURE INVESTIGATION
        # =================================================

        failure_data = None

        if failure_detected:
            finding, groq_used = investigate(trace)

            fid = "FAIL-" + uuid.uuid4().hex[:8].upper()

            f = Failure(
                failure_id=fid,
                workflow_id=wid,
                origin_agent=finding["origin_agent"],
                contributors=_dump(
                    finding["contributing_agents"]
                ),
                failure_type=finding["failure_type"],
                root_cause=finding["root_cause"],
                evidence=finding["evidence"],
                corrective_lesson=finding["corrective_lesson"],
                confidence=float(finding["confidence"]),
                validation_status="pending",
                hindsight_retained=False,
                groq_used=groq_used,
            )

            db.add(f)
            db.commit()

            failure_data = serialize_failure(f)

        return {
            "workflow_id": wid,
            "scenario": scenario,
            "status": w.status,
            "summary": w.summary,
            "executions": trace,
            "failure": failure_data,
        }

    finally:
        db.close()


def serialize_failure(f):
    return {
        "failure_id": f.failure_id,
        "workflow_id": f.workflow_id,
        "origin_agent": f.origin_agent,
        "contributing_agents": json.loads(f.contributors),
        "failure_type": f.failure_type,
        "root_cause": f.root_cause,
        "evidence": f.evidence,
        "corrective_lesson": f.corrective_lesson,
        "confidence": f.confidence,
        "validation_status": f.validation_status,
        "hindsight_retained": f.hindsight_retained,
        "groq_used": f.groq_used,
        "reviewer_note": f.reviewer_note,
    }



def approve_failure(fid, approved, note):
    db = SessionLocal()

    try:
        f = (
            db.query(Failure)
            .filter_by(failure_id=fid)
            .first()
        )

        if not f:
            return None

        # SQLite-side idempotency check.
        if approved and f.hindsight_retained:
            result = serialize_failure(f)
            result["retention_result"] = {
                "status": "already_retained",
                "failure_id": fid,
                "source": "database",
            }
            return result

        if not approved and f.hindsight_retained:
            raise ValueError("This lesson has already been retained.")

        retention_result = None

        if approved:
            workflow = (
                db.query(Workflow)
                .filter_by(workflow_id=f.workflow_id)
                .first()
            )

            scenario = (
                workflow.scenario
                if workflow
                else "unknown"
            )

            content = (
                f"Scenario: {scenario}. "
                f"Validated multi-agent failure {fid}. "
                f"Origin: {f.origin_agent}. "
                f"Contributors: {f.contributors}. "
                f"Failure: {f.failure_type}. "
                f"Root cause: {f.root_cause}. "
                f"Evidence: {f.evidence}. "
                f"Corrective lesson: {f.corrective_lesson}. "
                f"Human verified: {note}"
            )

            retention_result = memory.retain(
                content=content,
                context="AgentTrace human-approved failure memory",
                metadata={
                    "failure_id": fid,
                    "workflow_id": f.workflow_id,
                    "scenario": scenario,
                    "origin_agent": f.origin_agent,
                    "validation_status": "human_verified",
                    "contributors": f.contributors,
                },
            )

            # Mark retained only after retain returns successfully.
            f.validation_status = "approved"
            f.hindsight_retained = True

        else:
            f.validation_status = "rejected"
            f.hindsight_retained = False

        f.reviewer_note = note

        db.commit()

        result = serialize_failure(f)
        result["retention_result"] = retention_result

        return result

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
