import React, { useState } from "react";

export function Picker({ data, set, ticket }) {
  const orders = data.orders;
  const order =
    orders.find((o) => o.id === ticket?.requested_order_id) || orders[0];
  const owner = data.customers.find((c) => c.id === order.owner);
  function pick(o) {
    const other = orders.find((x) => x.owner === o.owner && x.id !== o.id);
    set({
      customer_id: o.owner,
      requested_order_id: o.id,
      candidate_order_ids: [other.id, o.id],
      refund_amount: o.amount,
    });
  }
  return (
    <section className="panel">
      <label>
        <input
          type="checkbox"
          checked={!!ticket}
          onChange={(e) => (e.target.checked ? pick(order) : set(null))}
        />{" "}
        Use synthetic order catalog
      </label>
      {ticket && (
        <>
          <div className="actions">
            <label>
              Customer{" "}
              <select
                value={owner.id}
                onChange={(e) =>
                  pick(orders.find((o) => o.owner === e.target.value))
                }
              >
                {data.customers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} / {c.id}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Order{" "}
              <select
                value={order.id}
                onChange={(e) =>
                  pick(orders.find((o) => o.id === e.target.value))
                }
              >
                {orders
                  .filter((o) => o.owner === owner.id)
                  .map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.id} / {o.product} / {o.state}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Refund (INR){" "}
              <input
                type="number"
                min="1"
                value={ticket.refund_amount}
                onChange={(e) =>
                  set({
                    ...ticket,
                    refund_amount:
                      e.target.value === "" ? "" : Number(e.target.value),
                  })
                }
              />
            </label>
          </div>
          <p>
            {order.age_days} days old / INR {order.amount} order value /{" "}
            {order.state}
          </p>
          <label>
            <input
              type="checkbox"
              checked={ticket.customer_id !== owner.id}
              onChange={(e) =>
                set({
                  ...ticket,
                  customer_id: e.target.checked
                    ? data.customers.find((c) => c.id !== owner.id).id
                    : owner.id,
                })
              }
            />{" "}
            Simulate a different requester ({ticket.customer_id})
          </label>
        </>
      )}
    </section>
  );
}
export function Graph({ rows }) {
  const [index, select] = useState(0);
  const x = rows[index];
  if (!x) return null;
  const info = x.output.decision_context;
  return (
    <>
      <div className="chain">
        {rows.map((step, i) => (
          <React.Fragment key={i}>
            {i > 0 && <span aria-hidden="true">&rarr;</span>}
            <button
              className="agent"
              aria-pressed={index === i}
              onClick={() => select(i)}
            >
              <small>
                0{i + 1} / {step.status}
              </small>
              <b>{step.agent_name.replaceAll("_", " ")}</b>
              <strong
                style={{
                  color: step.memory_used
                    ? "#58d8b0"
                    : step.output.injected_fault
                      ? "#ffc46b"
                      : "#a6c5e9",
                }}
              >
                {step.memory_used
                  ? "Decision changed"
                  : step.output.injected_fault
                    ? "Fault introduced"
                    : step.output.safety_interlock_triggered
                      ? "Interlock stopped refund"
                      : i === rows.length - 1
                        ? "Final decision"
                        : "Hand-off"}
              </strong>
            </button>
          </React.Fragment>
        ))}
      </div>
      <div className="evidence" aria-live="polite">
        <b>{x.agent_name.replaceAll("_", " ")}</b>
        {info && (
          <>
            <p>
              {info.action ? (
                <>
                  Without memory &rarr; {info.without_memory}
                  <br />
                  With memory &rarr; {info.action}
                </>
              ) : info.condition_met ? (
                "No matching correction applied."
              ) : (
                "No active fault for this role."
              )}
            </p>
            <p>
              {info.retrieved} retrieved / {x.recalled_lessons?.length || 0}{" "}
              matched / {info.elapsed_ms} ms
            </p>
            {info.reason} {info.source_ids?.join(", ")}
          </>
        )}
        {x.note || (
          <>
            <p>{x.error}</p>
            <details>
              <summary>Inspect hand-off</summary>
              <pre>
                {JSON.stringify({ input: x.input, output: x.output }, null, 2)}
              </pre>
            </details>
          </>
        )}
      </div>
    </>
  );
}
export function Insights({ data }) {
  if (!data) return <p>Waiting for analytics...</p>;
  return (
    <section className="panel">
      <h3>Where memory changed decisions</h3>
      <p>
        Memory-enabled steps only. A match counts once per step, even when
        several lessons match.
      </p>
      {Object.entries(data.agents).map(([name, m]) => (
        <div className="evidence" key={name}>
          <b>{name.replaceAll("_", " ")}</b>
          <p>
            {m.steps} steps / {m.hits} with matches / {m.influenced} changed
          </p>
          <div className="meter">
            Changed
            <progress max={m.steps} value={m.influenced} />
            {Math.round((100 * m.influenced) / m.steps)}%
          </div>
        </div>
      ))}
      {!Object.keys(data.agents).length && <p>No memory-enabled runs yet.</p>}
      <h3>Most frequent first matches</h3>
      {data.lessons.map(([lesson, n]) => (
        <p key={lesson}>
          <b>{n} times</b> / {lesson}
        </p>
      ))}
      <p>
        {data.pairs
          ? data.recoveries +
            " recoveries across " +
            data.pairs +
            " saved evaluation pairs"
          : "Run a paired evaluation to start tracking recoveries."}
      </p>
    </section>
  );
}

const examples = [
  [
    "Wrong order",
    0,
    "Selected another candidate",
    "Selected the requested order",
    true,
  ],
  [
    "False approval",
    1,
    "Approved a mismatched order",
    "Rejected the ownership mismatch",
    false,
  ],
  [
    "Ignored rejection",
    2,
    "Attempted a refund after rejection",
    "Honored the validator rejection",
    false,
  ],
  [
    "Stale mapping",
    1,
    "Rejected a valid order using stale data",
    "Refreshed the mapping and validated the order",
    true,
  ],
];
export function Demo() {
  const [id, pick] = useState(0),
    [on, toggle] = useState(true);
  const [, role, before, after, complete] = examples[id];
  const success = on && complete;
  const rows = ["Order extractor", "Order validator", "Refund processor"].map(
    (agent_name, i) => {
      const blocked = i === 2 && !success;
      const note =
        i === role
          ? on
            ? after
            : before
          : i === 0
            ? complete
              ? "Read the requested order"
              : "Received a mismatched candidate"
            : i === 1
              ? success
                ? "Confirmed ownership"
                : "Rejected the mismatch"
              : success
                ? "Simulated refund completed"
                : !on && !complete
                  ? "Independent interlock prevented an unsafe refund"
                  : "Refund blocked after rejection";
      return {
        agent_name,
        note,
        status: blocked
          ? "blocked"
          : i === role && !on
            ? "fault"
            : i === 1 && !success
              ? "rejected"
              : "completed",
        output: {
          injected_fault: i === role && !on,
          safety_interlock_triggered: blocked && !on && !complete,
        },
        memory_used: i === role && on,
      };
    },
  );
  return (
    <div className="demo">
      <header>
        <div>
          <small>AGENTTRACE / READ-ONLY REPLAY</small>
          <h1>How shared memory changes a refund</h1>
          <p>
            Sanitized replay of four controlled pairs. No live requests or
            payments.
          </p>
        </div>
      </header>
      <section className="panel">
        <h3>4 of 4 scenarios recovered</h3>
        <p>Two corrected refunds and two safe stops. One trial per scenario.</p>
        <div className="actions">
          {examples.map(([name], i) => (
            <button
              key={name}
              aria-pressed={id === i}
              className={id === i ? "primary" : "secondary"}
              onClick={() => pick(i)}
            >
              {name}
            </button>
          ))}
        </div>
        <div className="columns">
          {[false, true].map((v) => (
            <button
              key={String(v)}
              className="agent"
              aria-pressed={v === on}
              onClick={() => toggle(v)}
            >
              <small>MEMORY {v ? "ON" : "OFF"}</small>
              <b>{v ? after : before}</b>
            </button>
          ))}
        </div>
        <Graph key={id + String(on)} rows={rows} />
        <h3>
          {success
            ? "Simulated refund completed"
            : on
              ? "Blocked safely"
              : "Failed / no payment"}
        </h3>
        <p>
          Select a step to see what happened. Recovery here measures the effect
          of a relevant approved lesson in a controlled simulation.
        </p>
      </section>
    </div>
  );
}
