import React, { useState } from "react";
import {
  Brain,
  ArrowRight,
  ShieldCheck,
  CircleAlert,
  CheckCircle2,
  GitBranch,
  Database,
  Search,
  UserCheck,
} from "lucide-react";
import "./showcase.css";

const roles = ["Order extractor", "Order validator", "Refund processor"];
// Public copy contains only reviewed summaries of the four controlled cases.
const cases = [
  {
    name: "Wrong order",
    role: 0,
    before: "Selected another order",
    after: "Selected the requested order",
    lesson: "Match the selected ID to the requested order before validation.",
    complete: true,
  },
  {
    name: "False approval",
    role: 1,
    before: "Approved a mismatched order",
    after: "Rejected the order mismatch",
    lesson:
      "Reject the request if the selected order does not match the customer request.",
  },
  {
    name: "Ignored rejection",
    role: 2,
    before: "Tried to refund a rejected order",
    after: "Stopped at the rejection",
    lesson:
      "Proceed only with explicit validator approval. A rejection must stop processing.",
  },
  {
    name: "Stale mapping",
    role: 1,
    before: "Rejected a valid order",
    after: "Refreshed the order mapping",
    lesson: "Refresh an outdated order mapping before checking ownership.",
    complete: true,
  },
];
const stages = [
  [CircleAlert, "Detect", "Trace the first faulty decision."],
  [UserCheck, "Review", "A human checks the evidence."],
  [Database, "Retain", "Hindsight stores the approved lesson."],
  [Search, "Recall", "Match it to the role and active fault."],
  [ShieldCheck, "Apply", "Correct the decision and verify the result."],
];
export function Cycle() {
  return (
    <div className="cycle">
      {stages.map(([Icon, title, detail], i) => (
        <div key={title}>
          <Icon size={19} />
          <b>
            {i + 1}. {title}
          </b>
          <span>{detail}</span>
        </div>
      ))}
    </div>
  );
}

function outcomes(result, key) {
  const counts = {};
  for (const pair of result.pairs) {
    const value = pair[key].status.replaceAll("_", " ");
    counts[value] = (counts[value] || 0) + 1;
  }
  return Object.entries(counts)
    .map(([label, n]) => (result.pairs.length > 1 ? n + " " : "") + label)
    .join(", ");
}
export function Comparison({ report, onPick }) {
  const rows = report
    ? report.results.map((r) => [
        r.scenario.replaceAll("_", " "),
        outcomes(r, "baseline"),
        outcomes(r, "memory_enabled"),
        r.recovery_count + " / " + r.trials,
      ])
    : cases.map((c) => [
        c.name,
        "Failed",
        c.complete ? "Completed" : "Blocked safely",
        "1 / 1",
      ]);
  return (
    <div className="pairgrid">
      <table>
        <thead>
          <tr>
            {["Scenario", "Memory off", "Memory on", "Recovered"].map((t) => (
              <th key={t}>{t}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, off, on, score], i) => (
            <tr key={name}>
              <th scope="row">
                {onPick ? (
                  <button onClick={() => onPick(i)}>
                    {name} <ArrowRight size={14} />
                  </button>
                ) : (
                  name
                )}
              </th>
              <td>{off}</td>
              <td>{on}</td>
              <td>{score}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Stateless browser exercise. An unrelated or absent lesson must leave the fault active.
function simulate(id, enabled, evidence) {
  const c = cases[id],
    applied = enabled && evidence === "match";
  const matches = id === 3 || (id === 0 && applied);
  const stale = id === 3 && !applied;
  const approved = (id === 1 && !applied) || (matches && !stale);
  const attempt = approved || (id === 2 && !applied);
  const paid = attempt && approved && matches && !stale;
  const gate = attempt && !paid;
  const trace = [
    matches ? "Selected the requested order" : "Selected a different candidate",
    stale
      ? "Rejected using stale data"
      : approved
        ? "Approved the order"
        : "Rejected the mismatch",
    gate
      ? "Safety check blocked the attempt"
      : paid
        ? "Simulated refund completed"
        : "Stopped without attempting payment",
  ];
  trace[c.role] = applied ? c.after : c.before;
  return {
    trace,
    applied,
    gate,
    paid,
    outcome: !applied ? "Failed" : paid ? "Completed" : "Blocked safely",
  };
}

import Judge from "./Judge";

export function Demo() {
  const [judge, set] = useState(location.hash === "#judge");
  React.useEffect(() => {
    function changed() {
      set(location.hash === "#judge");
      window.scrollTo(0, 0);
    }
    window.addEventListener("hashchange", changed);
    return () => window.removeEventListener("hashchange", changed);
  }, []);
  return judge ? <Judge /> : <Guided />;
}
function Guided() {
  const [id, choose] = useState(2),
    [evidence, setEvidence] = useState("match"),
    [step, select] = useState(2);
  const c = cases[id];
  const off = simulate(id, false, evidence),
    on = simulate(id, true, evidence);
  function pick(i) {
    choose(i);
    select(cases[i].role);
    setEvidence("match");
  }
  return (
    <div className="showcase">
      <header>
        <div className="wordmark">
          <Brain />
          AgentTrace
        </div>
        <div className="links">
          <a href="#results">Results</a>
          <a href="#learning">How it learns</a>
          <a href="https://github.com/HimaHarika282/AgentTrace">
            GitHub &#8599;
          </a>
        </div>
      </header>
      <div className="intro" id="compare">
        <div>
          <small>REFUND WORKFLOWS &nbsp; / &nbsp; HINDSIGHT</small>
          <h1>What changed after the failure?</h1>
          <p>
            Compare the same request across three agents. Select a scenario to
            see where an approved lesson changes the decision.
          </p>
          <a className="judgeLink" href="#judge">
            Open live judge dashboard &rarr;
          </a>
          <p className="judgeHint">
            Run the backend with read-only Hindsight recall, or explore the
            browser simulation below.
          </p>
        </div>
        <a href="#results" className="score">
          <small>HOSTED EVALUATION #3</small>
          <b>
            4 / 4 <span>recovered</span>
          </b>
          <span>8 simulations &middot; 4 paired cases</span>
        </a>
      </div>
      <section className="lab">
        <div className="scenarios">
          {cases.map(({ name }, i) => (
            <button key={name} aria-pressed={id === i} onClick={() => pick(i)}>
              {name}
            </button>
          ))}
        </div>
        <div className="controls">
          <span>
            <GitBranch size={16} /> Interactive simulation
          </span>
          <label>
            Recalled evidence{" "}
            <select
              value={evidence}
              onChange={(e) => {
                setEvidence(e.target.value);
                select(c.role);
              }}
            >
              <option value="match">Matching lesson</option>
              <option value="other">Unrelated lesson</option>
              <option value="none">No lesson</option>
            </select>
          </label>
        </div>
        <div className="sides" aria-live="polite">
          {[off, on].map((r, k) => (
            <article key={k} className={r.applied ? "improved" : "faulty"}>
              <div className="cap">
                <small>MEMORY {k ? "ON" : "OFF"}</small>
                <b>
                  {r.applied ? (
                    <CheckCircle2 size={16} />
                  ) : (
                    <CircleAlert size={16} />
                  )}
                  {r.outcome}
                </b>
              </div>
              <h2>{r.trace[c.role]}</h2>
              <p>
                {r.gate
                  ? "The independent safety check prevented payment."
                  : r.paid
                    ? "The order passed all checks. The refund was simulated."
                    : r.applied
                      ? "No payment attempt. The safety check did not need to intervene."
                      : "The order was rejected. No payment was attempted."}
              </p>
            </article>
          ))}
        </div>
        <div className="lesson">
          <Brain size={21} />
          <div>
            <b>
              {on.applied
                ? "Lesson applied by the " + roles[c.role].toLowerCase()
                : evidence === "other"
                  ? "Unrelated lesson ignored"
                  : "No lesson retrieved"}
            </b>
            <p>
              {on.applied
                ? c.lesson
                : evidence === "other"
                  ? "A shipping address correction does not resolve this refund fault. Both runs follow the same path."
                  : "Without applicable evidence, the fault persists even with memory enabled."}
            </p>
          </div>
        </div>
        <div className="stepbar">
          {roles.map((name, i) => (
            <button
              key={name}
              onClick={() => select(i)}
              aria-pressed={step === i}
            >
              <small>0{i + 1}</small> {name}
              {i === c.role && <span>{on.applied ? "Changed" : "Fault"}</span>}
            </button>
          ))}
        </div>
        <div className="steptext">
          <span>Off &nbsp; {off.trace[step]}</span>
          <ArrowRight size={16} />
          <span>On &nbsp; {on.trace[step]}</span>
        </div>
        <p className="caption">
          Runs in your browser using illustrative lessons. No live Hindsight
          calls, stored changes or real payments.
        </p>
      </section>
      <section className="block" id="results">
        <small>RECORDED RESULTS &nbsp; / &nbsp; EVALUATION #3</small>
        <h2>Two corrected refunds. Two safe stops.</h2>
        <p>
          One hosted trial per scenario with Hindsight. Recovery required the
          expected decision change and a safe outcome without intervention from
          the final safety check.
        </p>
        <Comparison
          onPick={(i) => {
            pick(i);
            document.getElementById("compare").scrollIntoView();
          }}
        />
        <p className="caption">
          These are four controlled cases. Changing the simulation above does
          not change the recorded results.
        </p>
      </section>
      <section className="block" id="learning">
        <small>SHARED MEMORY</small>
        <h2>How a failure becomes a lesson</h2>
        <Cycle />
        <p>
          AgentTrace uses predefined fault scenarios. Groq can help explain an
          incident. A reviewer decides what Hindsight retains. The workflow
          checks recalled evidence against approved incidents before applying a
          programmed correction. The payment safeguard always runs
          independently.
        </p>
      </section>
      <footer>
        AgentTrace &middot; Simulated refunds{" "}
        <a href="/dashboard/">Admin sign-in</a>
      </footer>
    </div>
  );
}
