import { Demo, Comparison, Cycle } from "./Showcase";
import { Graph, Insights, Picker } from "./Insights";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  GitBranch,
  Brain,
  RefreshCw,
  Play,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  BarChart3,
} from "lucide-react";
import "./style.css";
const API =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");
async function req(path, opts = {}) {
  let r = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!r.ok) {
    const error = await r.json().catch(() => null);
    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : "Request failed (" + r.status + ")",
    );
  }
  return r.json();
}
const scenarios = [
  "wrong_order_selection",
  "validator_false_approval",
  "processor_ignores_validation",
  "stale_order_mapping",
];
function download(name, content) {
  const url = URL.createObjectURL(
    new Blob([content], { type: "text/plain;charset=utf-8" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function bandReport(report) {
  return [
    "# AgentTrace review",
    "Check the paired traces locally. Flag missing recoveries and distinguish safe blocks from simulated refunds. Leave all retention decisions to the human reviewer.",
    report.interpretation,
    ...report.results.flatMap((r) => [
      "## " + r.scenario,
      ...r.pairs.map(
        (p) =>
          `- ${p.baseline.workflow_id} -> ${p.memory_enabled.workflow_id} | baseline verified ${p.recovery.baseline_verified} | interlock triggered at baseline ${p.recovery.baseline_interlock_triggered} | relevant lessons ${p.recovery.relevant_lessons} | recovered ${p.recovery.recovery_demonstrated} | outcome ${p.memory_enabled.status}`,
      ),
    ]),
  ].join("\n");
}
function Review({ failure, busy, ready, submit }) {
  const [choice, choose] = useState(null);
  const [note, write] = useState("");
  const [error, warn] = useState("");
  const [saving, save] = useState(false);
  if (failure.validation_status !== "pending")
    return (
      <p role="status">
        {failure.hindsight_retained
          ? "Approved and retained in Hindsight."
          : failure.validation_status === "rejected"
            ? "Rejected. No lesson retained."
            : failure.validation_status}
      </p>
    );
  if (choice === null)
    return (
      <>
        <div className="actions">
          <button
            disabled={busy || !ready}
            className="primary"
            onClick={() => choose(true)}
          >
            Approve and retain
          </button>
          <button
            disabled={busy}
            className="secondary"
            onClick={() => choose(false)}
          >
            Reject
          </button>
        </div>
        {!ready && <p>Approval requires a connection to Hindsight.</p>}
      </>
    );
  const length = note.trim().length;
  return (
    <form
      className="evidence"
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy || saving || length < 5 || length > 1000 || (choice && !ready))
          return;
        save(true);
        warn("");
        try {
          await submit(failure.failure_id, choice, note.trim());
        } catch (err) {
          warn(err.message);
        } finally {
          save(false);
        }
      }}
    >
      <b>
        {choice
          ? "Review before saving to Hindsight"
          : "Review before rejecting"}
      </b>
      <p>{failure.corrective_lesson}</p>
      <label>
        Reviewer note
        <textarea
          autoFocus
          required
          disabled={saving}
          rows={3}
          maxLength={1000}
          value={note}
          onChange={(e) => write(e.target.value)}
          placeholder={
            choice
              ? "Why is this lesson correct?"
              : "Why should this lesson be rejected?"
          }
        />
      </label>
      <p>
        {length} / 1000 characters. Enter at least 5.{" "}
        {choice
          ? "Confirming saves the lesson and note to shared memory."
          : "Rejecting does not save a lesson to Hindsight."}
      </p>
      {error && <p role="alert">{error}</p>}
      {saving && (
        <p role="status">
          {choice ? "Saving to Hindsight..." : "Saving decision..."}
        </p>
      )}
      <div className="actions">
        <button
          className="primary"
          disabled={
            busy || saving || length < 5 || length > 1000 || (choice && !ready)
          }
        >
          {choice ? "Confirm and retain" : "Confirm rejection"}
        </button>
        <button
          className="secondary"
          type="button"
          disabled={saving}
          onClick={() => {
            choose(null);
            write("");
            warn("");
          }}
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

function App() {
  const [catalog, C] = useState(null),
    [ticket, K] = useState(null),
    [analytics, L] = useState(null),
    [history, H] = useState([]),
    [varied, V] = useState(false);
  async function showReport(id) {
    B(true);
    try {
      R(await req("/api/evaluation/history/" + id));
      return true;
    } catch (e) {
      MSG(e.message);
    } finally {
      B(false);
    }
  }
  const [scenario, choose] = useState(scenarios[0]),
    [trials, T] = useState(1),
    [report, R] = useState(null);
  const [query, U] = useState(
      "Which approved lessons help prevent unsafe refunds?",
    ),
    [answer, A] = useState("");
  async function reflect() {
    B(true);
    A("");
    MSG("Consulting Hindsight...");
    try {
      A(
        (
          await req("/api/memory/reflect", {
            method: "POST",
            body: JSON.stringify({ query }),
          })
        ).answer,
      );
      MSG("");
    } catch (e) {
      MSG(e.message);
    } finally {
      B(false);
    }
  }
  function inspect(id) {
    setPage("Workflow traces");
    openFlow(id);
    window.scrollTo(0, 0);
  }
  const [page, setPage] = useState("Overview"),
    [stats, S] = useState({}),
    [flows, F] = useState([]),
    [fails, Q] = useState([]),
    [detail, D] = useState(null),
    [memory, M] = useState({}),
    [evaluation, E] = useState({}),
    [busy, B] = useState(false),
    [inject, I] = useState(true),
    [memEnabled, ME] = useState(true),
    [msg, MSG] = useState("");
  async function refresh() {
    try {
      const [a, b, c, d, e] = await Promise.all([
        req("/api/dashboard/stats"),
        req("/api/workflows"),
        req("/api/failures"),
        req("/api/memory/status"),
        req("/api/evaluation"),
      ]);
      S(a);
      F(b);
      Q(c);
      M(d);
      E(e);
      const [data, list, shop] = await Promise.all(
        [
          "/api/memory/analytics",
          "/api/evaluation/history",
          "/api/catalog",
        ].map((url) => req(url)),
      );
      L(data);
      H(list);
      C(shop);
      if (list.length && !report) {
        const latest = await req("/api/evaluation/history/" + list[0].id);
        R((old) => old || latest);
      }
    } catch (x) {
      MSG("Backend connection error: " + x.message);
    }
  }
  useEffect(() => {
    refresh();
  }, []);
  const evaluationPanel = React.useRef(null);
  useEffect(() => {
    if (page === "Evaluation") {
      evaluationPanel.current?.scrollIntoView({ block: "start" });
    }
  }, [page, report?.report_id]);

  async function run() {
    B(true);
    MSG("Running workflow…");
    try {
      let x = await req("/api/workflows/run", {
        method: "POST",
        body: JSON.stringify({
          ...ticket,
          failure_scenario: scenario,
          inject_failure: inject,
          memory_enabled: memEnabled,
        }),
      });
      await refresh();
      await openFlow(x.workflow_id);
      setPage("Workflow traces");
      MSG(x.summary);
    } catch (x) {
      MSG(x.message);
    } finally {
      B(false);
    }
  }
  async function openFlow(id) {
    D(null);
    try {
      D(await req("/api/workflows/" + id));
    } catch (x) {
      MSG(x.message);
    }
  }
  async function approve(id, approved, note) {
    B(true);
    MSG("");
    try {
      const { failure } = await req(`/api/failures/${id}/approve`, {
        method: "POST",
        body: JSON.stringify({ approved, reviewer_note: note }),
      });
      D((old) => (old?.failure?.failure_id === id ? { ...old, failure } : old));
      Q((old) => old.map((item) => (item.failure_id === id ? failure : item)));
      await refresh();
    } finally {
      B(false);
    }
  }
  const nav = [
    ["Overview", Activity],
    ["Workflow traces", GitBranch],
    ["Shared memory", Brain],
    ["Memory insights", Activity],
    ["Evaluation", BarChart3],
    ["Admin tools", ShieldCheck],
  ];
  return (
    <div className="app">
      <aside>
        <div className="brand">
          <div className="logo">
            <Brain />
          </div>
          <div>
            <b>AgentTrace</b>
            <small>REVIEWER WORKSPACE</small>
          </div>
        </div>
        <nav>
          {nav.map(([n, Icon]) => (
            <button
              className={page === n ? "active" : ""}
              onClick={() => setPage(n)}
              key={n}
            >
              <Icon size={18} />
              {n}
            </button>
          ))}
        </nav>
        <div className="foot">
          <i />{" "}
          {memory.error
            ? "Hindsight warning"
            : memory.initialized
              ? "Hindsight ready"
              : "Hindsight offline"}
        </div>
      </aside>
      <main>
        <header>
          <div>
            <small>MULTI-AGENT RELIABILITY</small>
            <h1>{page === "Overview" ? "Failure intelligence" : page}</h1>
            <p>Track how reviewed lessons change refund decisions.</p>
          </div>
          <button className="secondary" onClick={refresh}>
            <RefreshCw size={16} /> Refresh
          </button>
        </header>
        {msg && <div className="notice">{msg}</div>}
        {page === "Overview" && (
          <>
            <section className="panel">
              <div className="row">
                <div>
                  <small>LATEST PAIRED EVALUATION</small>
                  <h2>
                    {history.length
                      ? history[0].recovered +
                        " of " +
                        history[0].pairs +
                        " recovered"
                      : "No saved evaluation yet"}
                  </h2>
                </div>
                <button
                  className="secondary"
                  disabled={busy}
                  onClick={async () => {
                    const latest = history[0]?.id;
                    if (latest && latest !== report?.report_id) {
                      if (!(await showReport(latest))) return;
                    }
                    setPage("Evaluation");
                  }}
                >
                  Compare outcomes
                </button>
              </div>
              <p>
                {stats.validated_lessons ?? 0} approved lessons. Historical
                failures include deliberately injected faults.
              </p>
            </section>
            <section className="stats">
              {[
                ["Total workflows", stats.total_workflows, GitBranch],
                ["Completed", stats.completed, CheckCircle2],
                ["Blocked safely", stats.blocked_safely, ShieldCheck],
                ["Failed", stats.failed, AlertTriangle],
                ...(stats.running
                  ? [["Running", stats.running, Activity]]
                  : []),
                ...(stats.other ? [["Other", stats.other, Activity]] : []),
              ].map(([n, v, Icon]) => (
                <div key={n} className="stat">
                  <Icon />
                  <span>{n}</span>
                  <b>{v ?? 0}</b>
                </div>
              ))}
            </section>
            {catalog && <Picker data={catalog} set={K} ticket={ticket} />}
            <section className="panel run">
              <div>
                <small>CONTROLLED DEMONSTRATION</small>
                <h3>Run refund workflow</h3>
                <p>
                  Simulates order extraction, validation and refund processing.
                  No real payment is made.
                </p>
              </div>
              <label>
                <input
                  type="checkbox"
                  checked={memEnabled}
                  onChange={(e) => ME(e.target.checked)}
                />{" "}
                Shared memory enabled
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={inject}
                  onChange={(e) => I(e.target.checked)}
                />{" "}
                Inject failure
              </label>
              <label>
                Scenario{" "}
                <select
                  value={scenario}
                  onChange={(e) => choose(e.target.value)}
                >
                  {scenarios.map((n) => (
                    <option key={n} value={n}>
                      {n.replaceAll("_", " ")}
                    </option>
                  ))}
                </select>
              </label>
              <button className="primary" disabled={busy} onClick={run}>
                <Play size={16} />
                {busy ? "Running…" : "Run workflow"}
              </button>
            </section>
            <div className="columns">
              <section className="panel">
                <h3>Recent workflows</h3>
                {flows.slice(0, 8).map((x) => (
                  <button
                    key={x.workflow_id}
                    className="listrow"
                    onClick={() => {
                      openFlow(x.workflow_id);
                      setPage("Workflow traces");
                    }}
                  >
                    <div>
                      <b>{x.workflow_id}</b>
                      <small>
                        {x.scenario || "refund_validation"} · memory{" "}
                        {x.memory_enabled ? "on" : "off"}
                      </small>
                    </div>
                    <em className={x.status}>{x.status}</em>
                  </button>
                ))}
              </section>
              <section className="panel">
                <h3>Recently approved lessons</h3>
                {!fails.some((f) => f.validation_status === "approved") && (
                  <p>No approved lessons yet.</p>
                )}
                {fails
                  .filter((f) => f.validation_status === "approved")
                  .slice(0, 4)
                  .map((f) => (
                    <button
                      key={f.failure_id}
                      onClick={() => inspect(f.workflow_id)}
                      className="listrow"
                    >
                      <div>
                        <b>{f.corrective_lesson}</b>
                        <small>
                          {f.origin_agent} · {f.failure_type}
                        </small>
                      </div>
                      <em className={f.validation_status}>
                        {f.validation_status}
                      </em>
                    </button>
                  ))}
              </section>
            </div>
          </>
        )}
        {page === "Memory insights" && <Insights data={analytics} />}
        {page === "Workflow traces" && (
          <section className="panel">
            {detail && (
              <>
                <hr />
                <small>WORKFLOW EXECUTION DETAIL</small>
                <h2>{detail.workflow.workflow_id}</h2>
                <p>{detail.workflow.summary}</p>
                <Graph
                  key={detail.workflow.workflow_id}
                  rows={detail.executions}
                />
                <details>
                  <summary>Agent-level evidence and raw inputs</summary>
                  {detail.executions.map((x) => (
                    <div key={x.sequence_no} className="evidence">
                      <div className="row">
                        <b>
                          {x.sequence_no}. {x.agent_name}
                        </b>
                        <em className={x.status}>{x.status}</em>
                      </div>
                      {x.error && <p>{x.error}</p>}
                      <div className="twocol">
                        <div>
                          <small>INPUT</small>
                          <pre>{JSON.stringify(x.input, null, 2)}</pre>
                        </div>
                        <div>
                          <small>OUTPUT</small>
                          <pre>{JSON.stringify(x.output, null, 2)}</pre>
                        </div>
                      </div>
                      {x.recalled_lessons?.length > 0 && (
                        <div className="lessons">
                          <b>
                            Recalled Hindsight lessons (
                            {x.recalled_lessons.length})
                          </b>
                          {x.recalled_lessons.map((t, i) => (
                            <p key={i}>{t}</p>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </details>
                {detail.failure && (
                  <div className="failure">
                    <h3>Linked failure · {detail.failure.failure_id}</h3>
                    <p>
                      {detail.failure.groq_used
                        ? "Groq explanation"
                        : "Rule-based fallback"}{" "}
                      / {detail.failure.validation_status} /{" "}
                      {detail.failure.reviewer_note}
                    </p>
                    <Review
                      key={detail.failure.failure_id}
                      failure={detail.failure}
                      busy={busy}
                      ready={memory.initialized}
                      submit={approve}
                    />
                    <p>
                      <b>Origin:</b> {detail.failure.origin_agent}
                    </p>
                    <p>
                      <b>Root cause:</b> {detail.failure.root_cause}
                    </p>
                    <details>
                      <summary>Investigation evidence</summary>
                      <pre>{detail.failure.evidence}</pre>
                    </details>
                    <p>
                      <b>Corrective lesson:</b>{" "}
                      {detail.failure.corrective_lesson}
                    </p>
                  </div>
                )}
              </>
            )}
            <h3>Recorded workflow executions</h3>
            {flows.map((x) => (
              <button
                key={x.workflow_id}
                className="listrow"
                onClick={() => openFlow(x.workflow_id)}
              >
                <div>
                  <b>{x.workflow_id}</b>
                  <small>
                    {x.summary} · {x.created_at}
                  </small>
                </div>
                <em className={x.status}>{x.status}</em>
              </button>
            ))}
          </section>
        )}
        {page === "Shared memory" && (
          <section className="panel">
            <Cycle />
            <h3>Hindsight reflection</h3>
            <p>
              {memory.bank_id} / {memory.initialized ? "Ready" : "Unavailable"}
            </p>
            <textarea
              aria-label="Reflection question"
              value={query}
              maxLength={2000}
              onChange={(e) => U(e.target.value)}
            />
            <button
              className="primary"
              disabled={busy || !memory.initialized || query.trim().length < 5}
              onClick={reflect}
            >
              Reflect
            </button>
            {answer && <pre>{answer}</pre>}
            <hr />
            <h3>Failure review and retained lessons</h3>
            <p>Only approved lessons are retained in Hindsight.</p>
            {fails.map((f) => (
              <div key={f.failure_id} className="failure">
                <button
                  className="secondary"
                  onClick={() => inspect(f.workflow_id)}
                >
                  Trace {f.workflow_id}
                </button>
                <div className="row">
                  <b>{f.failure_id}</b>
                  <em className={f.validation_status}>{f.validation_status}</em>
                </div>
                <p>
                  <b>Origin:</b> {f.origin_agent} · <b>Contributors:</b>{" "}
                  {f.contributing_agents.join(", ")}
                </p>
                <p>
                  <b>Root cause:</b> {f.root_cause}
                </p>
                <p>
                  <b>Lesson:</b> {f.corrective_lesson}
                </p>
                <small>
                  Confidence estimate: {(f.confidence * 100).toFixed(0)}% ·
                  Hindsight retained: {String(f.hindsight_retained)} · Groq
                  investigator: {f.groq_used ? "used" : "fallback"}
                </small>
                <Review
                  key={f.failure_id}
                  failure={f}
                  busy={busy}
                  ready={memory.initialized}
                  submit={approve}
                />
              </div>
            ))}
          </section>
        )}
        {page === "Admin tools" && (
          <section className="panel">
            <h3>Private exports</h3>
            <a style={{ color: "#98cbff" }} href={API + "/api/history-check"}>
              Download workflow inventory (private)
            </a>
            {report && (
              <>
                <p>
                  Selected evaluation #{report.report_id}. Change the selection
                  in Evaluation.
                </p>
                <div className="actions">
                  <button
                    className="secondary"
                    onClick={() =>
                      download(
                        "evaluation.json",
                        JSON.stringify(report, null, 2),
                      )
                    }
                  >
                    Save full evidence (private)
                  </button>
                  <button
                    className="secondary"
                    onClick={() =>
                      download("AgentTrace-Band.md", bandReport(report))
                    }
                  >
                    Export Band review
                  </button>
                </div>
              </>
            )}
            <hr />
            {/* Aggregate operational metrics */}
            <h3>All workflow activity</h3>
            <p>
              Processor blocks include both failed workflows and safe stops.
              Memory-enabled runs can have any outcome.
            </p>
            <div className="stats">
              {[
                ["Workflows observed", evaluation.workflows_observed],
                ["Failed workflows", evaluation.failed_workflows],
                ["Processor blocks", evaluation.blocked_invalid_refunds],
                ["Memory-enabled runs", evaluation.memory_enabled_runs],
              ].map(([n, v]) => (
                <div key={n} className="stat">
                  <span>{n}</span>
                  <b>{v || 0}</b>
                </div>
              ))}
            </div>
            <a style={{ color: "#98cbff" }} href="/demo/">
              Open public comparison
            </a>
          </section>
        )}
        {page === "Evaluation" && (
          <section className="panel" ref={evaluationPanel}>
            {report && (
              <>
                <h2>
                  Evaluation #{report.report_id} /{" "}
                  {report.varied ? "Catalog" : "Standard"} /{" "}
                  {report.successful_memory_recoveries} of {report.total_pairs}{" "}
                  recovered
                </h2>
                <Comparison report={report} />
                <p>{report.interpretation}</p>
                <h3>Scenario evidence</h3>
                {report.results.map((r) => (
                  <details className="evidence" key={r.scenario}>
                    <summary>
                      {r.scenario.replaceAll("_", " ")} / {r.recovery_count} of{" "}
                      {r.trials} recovered ({Math.round(r.recovery_rate * 100)}
                      %)
                    </summary>
                    {r.pairs.map((p) => (
                      <div key={p.trial}>
                        <p>
                          Trial {p.trial} /{" "}
                          {p.recovery.baseline_verified
                            ? "Baseline verified"
                            : "Invalid baseline"}{" "}
                          / {p.recovery.relevant_lessons} relevant lessons /{" "}
                          {p.recovery.recovery_demonstrated
                            ? "Recovered"
                            : "Recovery unproven"}
                        </p>
                        {p.memory_enabled.executions.some((x) =>
                          ["error", "unavailable"].includes(
                            x.output.decision_context?.recall_status,
                          ),
                        ) && (
                          <p role="alert">
                            Hindsight retrieval failed. Check the service before
                            interpreting this pair.
                          </p>
                        )}
                        <div className="actions">
                          {["baseline", "memory_enabled"].map((k) => (
                            <button
                              key={k}
                              className="secondary"
                              onClick={() => inspect(p[k].workflow_id)}
                            >
                              {k.replaceAll("_", " ")} / {p[k].workflow_id} /{" "}
                              {p[k].status}
                            </button>
                          ))}
                        </div>
                      </div>
                    ))}
                  </details>
                ))}
              </>
            )}
            {history.length > 0 && (
              <div className="evidence">
                <label>
                  Evaluation history{" "}
                  <select
                    disabled={busy}
                    value={report?.report_id || ""}
                    onChange={(e) => showReport(e.target.value)}
                  >
                    {history.map((h) => (
                      <option key={h.id} value={h.id}>
                        #{h.id} / {new Date(h.date).toLocaleString()} /{" "}
                        {h.recovered} of {h.pairs}
                      </option>
                    ))}
                  </select>
                </label>
                <p>Recovery rate across the latest five runs</p>
                {history
                  .slice(0, 5)
                  .reverse()
                  .map((h) => (
                    <div className="meter" key={h.id}>
                      #{h.id}
                      <progress max="100" value={h.rate} />
                      {h.rate}%
                    </div>
                  ))}
              </div>
            )}
            <h3>Run a new evaluation</h3>
            <label>
              Trials per scenario{" "}
              <select
                disabled={busy}
                value={trials}
                onChange={(e) => T(Number(e.target.value))}
              >
                {Array.from({ length: 10 }, (_, i) => (
                  <option key={i}>{i + 1}</option>
                ))}
              </select>
            </label>
            <p>
              <label>
                <input
                  type="checkbox"
                  checked={varied}
                  onChange={(e) => V(e.target.checked)}
                />{" "}
                Use synthetic orders from a different customer each trial
              </label>
              <br />
              Creates {8 * trials} workflows and adds failures to the review
              queue. {memory.initialized ? "" : "Hindsight must be ready."}
            </p>
            <button
              className="primary"
              onClick={async () => {
                B(true);
                MSG("Running paired trials...");
                try {
                  let x = await req(
                    "/api/evaluation/run?trials_per_scenario=" +
                      trials +
                      "&varied=" +
                      varied,
                    { method: "POST" },
                  );
                  R(x);
                  MSG(
                    "Paired evaluation completed. Review the latest workflow traces.",
                  );
                  await refresh();
                } catch (e) {
                  MSG(e.message);
                } finally {
                  B(false);
                }
              }}
              disabled={busy || !memory.initialized}
            >
              Run paired evaluation
            </button>
          </section>
        )}
        <footer>
          AgentTrace · Shared failure intelligence powered by Hindsight
        </footer>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  location.pathname.startsWith("/demo/") ||
    (import.meta.env.DEV && location.pathname === "/demo") ? (
    <Demo />
  ) : (
    <App />
  ),
);
