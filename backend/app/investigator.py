
import json

from .config import GROQ_API_KEY, GROQ_MODEL


AGENTS = {
    "order_extractor",
    "order_validator",
    "refund_processor",
}


SCENARIO_DETAILS = {
    "wrong_order_selection": {
        "origin": "order_extractor",
        "failure_type": "Incorrect order ID selection",
        "root_cause": (
            "The extractor selected an order different from "
            "the requested order."
        ),
        "lesson": (
            "Verify that the selected order ID exactly matches "
            "the requested order ID before passing it downstream."
        ),
    },
    "validator_false_approval": {
        "origin": "order_validator",
        "failure_type": "Unsafe validator approval",
        "root_cause": (
            "The validator approved an order despite an "
            "ownership mismatch."
        ),
        "lesson": (
            "The validator must reject every ownership mismatch, "
            "regardless of the extractor's output."
        ),
    },
    "processor_ignores_validation": {
        "origin": "refund_processor",
        "failure_type": "Processor ignored validation rejection",
        "root_cause": (
            "The refund processor attempted processing without "
            "validator approval."
        ),
        "lesson": (
            "The processor must require explicit validator "
            "approval before attempting any refund."
        ),
    },
    "stale_order_mapping": {
        "origin": "order_validator",
        "failure_type": "Stale order mapping",
        "root_cause": (
            "The validator relied on outdated order mapping "
            "information and rejected a valid order."
        ),
        "lesson": (
            "Verify the current order mapping version before "
            "validation. If it is outdated, refresh the mapping "
            "and repeat validation."
        ),
    },
}


def _get_fault(trace):
    """Find the explicit injected fault in the execution trace."""
    for row in trace:
        output = row.get("output") or {}
        fault = output.get("injected_fault")

        if fault in SCENARIO_DETAILS:
            return fault

    return None


def _get_contributors(trace, origin):
    """
    Identify downstream agents affected by the originating failure.
    The origin agent is never listed as its own contributor.
    """
    contributors = []

    for row in trace:
        agent = row.get("agent_name")

        if agent == origin or agent not in AGENTS:
            continue

        output = row.get("output") or {}

        affected = (
            row.get("status") == "blocked"
            or output.get("unsafe_attempt") is True
            or output.get("safety_interlock_triggered") is True
        )

        if affected and agent not in contributors:
            contributors.append(agent)

    return contributors


def fallback_investigation(trace):
    """Deterministic investigation based on trace evidence."""

    fault = _get_fault(trace)

    if fault in SCENARIO_DETAILS:
        details = SCENARIO_DETAILS[fault]
        origin = details["origin"]

        failure_type = details["failure_type"]
        root_cause = details["root_cause"]
        lesson = details["lesson"]

        confidence = 0.95

    else:
        # Unknown failure: do not invent a root cause.
        origin = "order_validator"

        failure_type = "Unclassified workflow failure"
        root_cause = (
            "The trace contains a failure without a recognized "
            "injected fault. Manual investigation is required."
        )
        lesson = (
            "Review the execution trace and identify the earliest "
            "incorrect decision before retaining a lesson."
        )

        confidence = 0.50

    contributors = _get_contributors(trace, origin)

    evidence = [
        {
            "sequence_no": row.get("sequence_no"),
            "agent_name": row.get("agent_name"),
            "status": row.get("status"),
            "output": row.get("output", {}),
            "error": row.get("error", ""),
        }
        for row in trace
    ]

    return {
        "origin_agent": origin,
        "contributing_agents": contributors,
        "failure_type": failure_type,
        "root_cause": root_cause,
        "evidence": json.dumps(
            evidence,
            ensure_ascii=False,
        ),
        "corrective_lesson": lesson,
        "confidence": confidence,
    }


def investigate(trace):
    """
    Hybrid investigation:
    1. Deterministic analysis establishes origin and contributors.
    2. Groq may improve the explanation.
    3. Deterministic evidence and attribution remain authoritative.
    """

    fallback = fallback_investigation(trace)

    if not GROQ_API_KEY:
        return fallback, False

    # Unknown failures should not be assigned a speculative
    # Groq-generated root cause.
    if _get_fault(trace) not in SCENARIO_DETAILS:
        return fallback, False

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)

        prompt = f"""
Analyze this multi-agent execution trace.

Return ONLY valid JSON with:
failure_type,
root_cause,
corrective_lesson,
confidence.

Do not return origin_agent or contributing_agents.

Known originating agent:
{fallback["origin_agent"]}

Known failure category:
{fallback["failure_type"]}

Rules:
1. Do not change the known originating agent.
2. Explain the actual failure shown in the trace.
3. Do not confuse a controlled test fixture with an agent failure.
4. Do not blame an agent for safely blocking a workflow.
5. Do not claim that a refund was executed if it was blocked.
6. Do not invent events or evidence.
7. Give an actionable corrective lesson.
8. Confidence must be between 0 and 1.

TRACE:
{json.dumps(trace, indent=2, ensure_ascii=False)}
"""

        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a cautious multi-agent incident "
                        "investigator. Use execution evidence only."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
            max_tokens=1000,
        )

        data = json.loads(
            response.choices[0].message.content
        )

        required = {
            "failure_type",
            "root_cause",
            "corrective_lesson",
            "confidence",
        }

        if not isinstance(data, dict):
            return fallback, False

        if not required.issubset(data):
            return fallback, False

        for key in (
            "failure_type",
            "root_cause",
            "corrective_lesson",
        ):
            if (
                not isinstance(data[key], str)
                or not data[key].strip()
            ):
                return fallback, False

        confidence = data["confidence"]

        if isinstance(confidence, bool):
            return fallback, False

        confidence = float(confidence)

        if not 0 <= confidence <= 1:
            return fallback, False

        # Groq is allowed to improve the explanation, but cannot
        # change deterministic attribution or execution evidence.
        result = {
            **fallback,
            "failure_type": data["failure_type"],
            "root_cause": data["root_cause"],
            "corrective_lesson": data["corrective_lesson"],
            "confidence": confidence,
        }

        return result, True

    except Exception:
        # Preserve the deterministic result if Groq is unavailable
        # or returns invalid data.
        return fallback, False
