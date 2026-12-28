import { useState } from "react";
import { COLORS, KINDS, type Source } from "./api";

const STATUS = { healthy: "Meeting contract", failing: "Breaking contract", stale: "Feed is silent", waiting: "Waiting for data" };

function Lane({ source }: { source: Source }) {
  const [fault, setFault] = useState("schema_drift");
  const [note, setNote] = useState("");

  const inject = async () => {
    const response = await fetch("/api/faults", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: source.name, kind: fault, seconds: fault === "silent_feed" ? source.freshness_seconds + 20 : 20 }),
    }).catch(() => null);
    setNote(response?.ok ? "" : "Could not inject the fault");
  };

  return (
    <li className={`lane ${source.status}`} style={{ "--feed": COLORS[source.name] } as React.CSSProperties}>
      <div className="node feed">
        <h3>{source.title}</h3>
        <p>
          {source.records.toLocaleString()} records, last {source.age_seconds === null ? "-" : `${Math.round(source.age_seconds)}s`} ago
        </p>
        <div className="breaker">
          <select aria-label={`Fault for ${source.title}`} value={fault} onChange={(e) => setFault(e.target.value)}>
            {Object.entries(KINDS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
          <button onClick={inject} disabled={!!source.fault}>{source.fault ? "Running" : "Break feed"}</button>
        </div>
        {note && <p role="alert">{note}</p>}
      </div>
      <span className="wire" aria-hidden="true" />
      <div className="node contract">
        <strong>{source.recent_pass_rate === null ? "-" : `${source.recent_pass_rate}%`}</strong>
        <span>passing, last 30s</span>
        <em>{STATUS[source.status]}</em>
        <small>Freshness limit {source.freshness_seconds}s</small>
      </div>
      <span className="wire" aria-hidden="true" />
      <ul className="node sinks">
        {source.downstream.map((name) => (
          <li key={name}>
            {name}
            <span>{source.status === "healthy" ? "Trusted" : source.status === "waiting" ? "Pending" : "At risk"}</span>
          </li>
        ))}
      </ul>
    </li>
  );
}

export default function Pipeline({ sources }: { sources: Source[] }) {
  return (
    <section>
      <header className="section">
        <h2>Data lineage</h2>
        <p>Each feed is checked against its contract before anything downstream uses it.</p>
      </header>
      <ol className="lanes">
        {sources.map((s) => <Lane key={s.name} source={s} />)}
      </ol>
    </section>
  );
}
