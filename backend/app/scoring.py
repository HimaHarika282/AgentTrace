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


def score_pair(scenario, baseline, learned):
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
    return recovery
