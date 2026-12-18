import React, { useEffect, useState } from "react";
import { Brain, ArrowLeft, Play } from "lucide-react";
import { Graph, Picker } from "./Insights";

const names = {
  processor_ignores_validation: "Ignored rejection",
  wrong_order_selection: "Wrong order",
  validator_false_approval: "False approval",
  stale_order_mapping: "Stale mapping",
};
const modes = {
  pair: "Compare off / on",
  single: "Single workflow",
  suite: "Evaluate all four",
};
function Trace({ item }) {
  const [selected, set] = useState(item.runs.length - 1);
  const run = item.runs[selected];
  const end = run.steps[2].output;
  const target = run.steps.find((x) => x.output.decision_context.condition_met);
  const info = target?.output.decision_context;
  const status = info?.recall_status;
  return (
    <article className="panel">
      <div className="row">
        <h3>{names[item.scenario]}</h3>
        {item.recovery && (
          <b>
            {item.recovery.recovery_demonstrated
              ? "Recovered"
              : "Recovery unproven"}
          </b>
        )}
      </div>
      <div className="runTabs">
        {item.runs.map((x, i) => (
          <button key={i} aria-pressed={i === selected} onClick={() => set(i)}>
            Memory {x.memory ? "on" : "off"} &middot;{" "}
            {x.status.replaceAll("_", " ")}
          </button>
        ))}
      </div>
      <p>
        {end.simulated_refund
          ? "Simulated refund completed."
          : end.safety_interlock_triggered
            ? "The independent safety check prevented payment."
            : "No payment attempted."}{" "}
        {run.issues.join(" / ")}
      </p>
      <div className="notice">
        {!run.memory ? (
          "Memory disabled. No Hindsight request."
        ) : !target ? (
          "No applicable fault. Recall skipped."
        ) : status === "error" || status === "unavailable" ? (
          "Hindsight retrieval failed. Try again later."
        ) : (
          <>
            Live Hindsight &middot; {info.retrieved} retrieved &middot;{" "}
            {target.matched} matched &middot;{" "}
            {target.memory_used ? "Decision changed" : "No correction applied"}
          </>
        )}
        {run.rule && <p>Applied rule &mdash; {run.rule}</p>}
        {run.cause && <p>Fault &mdash; {run.cause}</p>}
      </div>
      <Graph
        key={selected}
        rows={run.steps}
        initial={Math.max(0, run.steps.indexOf(target))}
      />
    </article>
  );
}
export default function Judge() {
  const [mode, M] = useState("pair"),
    [scenario, S] = useState("processor_ignores_validation"),
    [enabled, E] = useState(true),
    [inject, I] = useState(true),
    [data, D] = useState(null),
    [ticket, T] = useState(null),
    [busy, B] = useState(false),
    [error, A] = useState(""),
    [results, R] = useState(null);
  useEffect(() => {
    window.scrollTo(0, 0);
    fetch("/judge/catalog")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(D)
      .catch(() =>
        A("Catalog unavailable. Standard trials are still available."),
      );
  }, []);
  async function run() {
    B(true);
    A("");
    R(null);
    try {
      const body = {
        mode,
        scenario,
        inject_failure: inject,
        memory_enabled: enabled,
      };
      if (ticket && mode !== "suite") {
        const order = data.orders.find(
          (o) => o.id === ticket.requested_order_id,
        );
        Object.assign(body, {
          order: order.id,
          different_requester: ticket.customer_id !== order.owner,
          amount: ticket.refund_amount,
        });
      }
      const r = await fetch("/judge/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const x = await r.json();
      if (!r.ok)
        throw Error(
          typeof x.detail === "string"
            ? x.detail
            : "Check your synthetic order and enter a whole amount from 1 to 100000.",
        );
      R(x.results);
    } catch (e) {
      A(
        e instanceof SyntaxError
          ? "Service unavailable. Try again shortly."
          : e.message,
      );
    } finally {
      B(false);
    }
  }
  const suite = mode === "suite",
    single = mode === "single";
  return (
    <div className="judge">
      <header>
        <div className="wordmark">
          <Brain /> AgentTrace
        </div>
        <a href="#compare">
          <ArrowLeft size={15} /> Guided comparison
        </a>
      </header>
      <small>JUDGE DASHBOARD &nbsp; / &nbsp; LIVE BACKEND</small>
      <h1>Test a refund decision</h1>
      <p>
        Start with the same rejected order twice. Inspect the processor to see
        whether it stopped on its own or the safety check intervened.
      </p>
      <fieldset
        disabled={busy}
        onChangeCapture={() => {
          R(null);
          A("");
        }}
      >
        <div className="runTabs">
          {Object.entries(modes).map(([key, title]) => (
            <button
              key={key}
              aria-pressed={mode === key}
              onClick={() => {
                M(key);
                R(null);
                A("");
              }}
            >
              {title}
            </button>
          ))}
        </div>
        <div className="panel">
          {!suite && (
            <label>
              Failure scenario{" "}
              <select value={scenario} onChange={(e) => S(e.target.value)}>
                {Object.entries(names).map(([key, title]) => (
                  <option key={key} value={key}>
                    {title}
                  </option>
                ))}
              </select>
            </label>
          )}
          {single && (
            <div className="actions">
              <label>
                <input
                  type="checkbox"
                  checked={enabled}
                  onChange={(e) => E(e.target.checked)}
                />{" "}
                Shared memory
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={inject}
                  onChange={(e) => I(e.target.checked)}
                />{" "}
                Inject failure
              </label>
            </div>
          )}
          {suite && (
            <b>Eight standard workflows &middot; one pair per scenario</b>
          )}
          {!suite && data && <Picker ticket={ticket} data={data} set={T} />}
          <p>
            {single && (!enabled || !inject)
              ? "No Hindsight request for this run."
              : "Read-only Hindsight recall for the affected agent. Up to " +
                (suite ? "four queries." : "one query.")}{" "}
            Shared usage limits apply.
          </p>
          <button className="primary" onClick={run}>
            <Play size={16} />
            {busy
              ? "Running..."
              : suite
                ? "Run four pairs"
                : single
                  ? "Run workflow"
                  : "Run comparison"}
          </button>
        </div>
      </fieldset>
      {error && (
        <div className="notice" role="alert">
          {error}
        </div>
      )}
      {results && (
        <div aria-live="polite">
          {!single && (
            <h2>
              {results.filter((x) => x.recovery.recovery_demonstrated).length}{" "}
              of {results.length} recovered
            </h2>
          )}
          {results.map((x) => (
            <Trace key={x.scenario} item={x} />
          ))}
        </div>
      )}
      <p>
        Synthetic orders only. Results last until you change the controls or
        leave. No payments, approvals, memory writes or saved workflow records.
        Only predefined corrections are shown.
      </p>
    </div>
  );
}
