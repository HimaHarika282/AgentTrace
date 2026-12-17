# Architecture and design decisions

## Responsibility boundaries
- **Orchestrator** owns workflow ordering and records each agent's input/output.
- **Agents** are narrowly scoped decision functions. The demo's extraction error is controlled for reproducibility; the independent processor interlock checks approval, exact candidate match and mapping freshness even when the validator is deliberately faulty. Ownership is simulated by candidate membership and order equality. Customer identity is not independently verified.
- **SQLite** is the authoritative event ledger for exact workflow IDs, ordered executions, approval status and evaluation counts.
- **Groq** is used by the failure investigator to interpret a trace and propose failure type, cause, lesson and confidence as structured JSON.
- **Hindsight** stores only human-approved lessons and retrieves semantically relevant lessons before agent decisions.
- **Human reviewer** approves/rejects proposed lessons before promotion into shared fleet memory.

## Why memory is not the safety boundary
A retrieved memory is advisory context and may be incomplete or stale. The validator independently requires an exact requested-order match; the processor independently requires approval and ownership match. This prevents a stale/incorrect memory from authorizing a refund.

## Evaluation protocol
For a manual teaching demonstration, use paired runs with the same input. The automated suite instead compares against the already approved bank without changing it.
1. Baseline, memory disabled, failure injection enabled.
2. Approve the trace-derived lesson.
3. Memory enabled, same failure injection and request.
4. Inspect actual recall evidence and decisions.
5. Repeat across distinct order IDs and include a nonmatching candidate case.

Report measured results only. Suggested metrics:
- attribution accuracy = correctly identified origin/contributors / reviewed failures
- recall relevance = useful recalled lessons / recalled lessons reviewed
- blocked unsafe action count = invalid workflows in which processor did not execute
- recurrence reduction = (baseline recurrence rate - memory recurrence rate) / baseline recurrence rate

Do not claim memory alone is responsible for blocking the invalid refund: deterministic safety checks are also active.
