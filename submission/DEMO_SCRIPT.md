# 3-minute demo script

Prepare one paired trial in the same tab before recording. Keep private lesson content and credentials out of the recording.

**0:00–0:20 — Problem**
Multi-agent workflows can propagate an early mistake. AgentTrace records the execution chain and turns validated failures into shared memory.

**0:20–0:55 — Reproduce**
Run the refund workflow with memory OFF and failure injection ON. Show the wrong order selected, the validator's rejection, and the processor blocked. Open the trace to show the evidence.

**0:55–1:30 — Investigate and validate**
Explain that the trace identifies the origin and affected agents. Show whether Groq or the fallback supplied the explanation and proposed lesson. A human checks the trace and approves. Show the approval event and Hindsight retain.

**1:30–2:15 — Learn across runs**
Run a new workflow with memory ON. Show Hindsight recall in each agent's input and show the corrected extraction/validation behavior. Point out that the hard safety gate remains independent of memory.

**2:15–2:45 — Hindsight**
Show the retained lesson and explain retain, recall and reflect. Use Reflect in Shared memory. Open a completed evaluation, expand the processor pair and show the blocked baseline versus a learned refusal if observed. Export the Band review and show it in an authorized room.

**2:45–3:00 — Limitations**
The refund is simulated, failure injection is controlled, and root-cause proposals require human review. The system demonstrates reusable failure knowledge, not guaranteed elimination of all agent errors.

## Recording reference

[Offline processor trace](processor-offline.png) shows the deterministic fallback with memory disabled and a simulated unsafe attempt. The screenshot comes from a temporary test ledger. For a live demonstration, capture fresh evidence and show the actual investigation source.
