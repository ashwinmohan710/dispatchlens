import { useEffect, useRef, useState } from "react";
import { KINDS } from "./api";

interface Issue { kind: string; field: string; detail: string }
interface Result {
  error: string | null;
  lines: { line: number; issues: Issue[] }[];
  changes: { breaking: boolean; field: string; message: string }[];
}

const SOURCES = { booking: "Cargo booking", warehouse_scan: "Warehouse scan", flight_manifest: "Flight manifest" };
const ROW = 22;

function Editor({ label, value, onChange, marks, jump }: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  marks: Map<number, "good" | "bad">;
  jump?: { line: number; at: number };
}) {
  const area = useRef<HTMLTextAreaElement>(null);
  const [scroll, setScroll] = useState(0);
  const count = value.split("\n").length;

  useEffect(() => {
    if (jump && area.current) area.current.scrollTo({ top: (jump.line - 3) * ROW, left: 0 });
  }, [jump]);

  return (
    <div className="editor">
      <div className="gutter" aria-hidden>
        <div style={{ transform: `translateY(${-scroll}px)` }}>
          {Array.from({ length: count }, (_, i) => <span key={i} className={marks.get(i + 1)}>{i + 1}</span>)}
        </div>
      </div>
      <div className="code">
        <div className="bands" aria-hidden>
          {[...marks].filter(([, m]) => m === "bad").map(([n]) => <i key={n} className={jump?.line === n ? "focus" : ""} style={{ top: 10 + (n - 1) * ROW - scroll }} />)}
        </div>
        <textarea ref={area} aria-label={label} value={value} wrap="off" spellCheck={false}
          onChange={(e) => onChange(e.target.value)} onScroll={(e) => setScroll(e.currentTarget.scrollTop)} />
      </div>
    </div>
  );
}

export default function Workbench() {
  const [source, setSource] = useState("booking");
  const [contract, setContract] = useState("");
  const [records, setRecords] = useState("");
  const [asOf, setAsOf] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [jump, setJump] = useState<{ line: number; at: number }>();
  const [round, setRound] = useState(0);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let stale = false;
    setResult(null);
    setContract("");
    setRecords("");
    fetch(`/api/workbench/${source}`)
      .then((r) => r.json())
      .then((s) => {
        if (stale) return;
        setContract(JSON.stringify(s.contract, null, 2).replace(/\{\n\s+("type": [^\n]+(,\n\s+"[^\n]+)*)\n\s+\}/g, (_, body) => `{ ${body.replace(/\n\s+/g, " ")} }`)
          .replace(/\[\n\s+("[^[\]{}]*?)\n\s+\]/g, (_, body) => `[${body.replace(/\n\s+/g, " ")}]`));
        setRecords(s.records);
        setAsOf(s.as_of);
        setOffline(false);
      })
      .catch(() => setOffline(true));
    return () => { stale = true; };
  }, [source, round]);

  useEffect(() => {
    if (!contract) return;
    const abort = new AbortController();
    const timer = window.setTimeout(async () => {
      try {
        const response = await fetch("/api/workbench/check", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ source, contract, records, as_of: asOf }),
          signal: abort.signal,
        });
        if (!response.ok) throw new Error();
        setResult(await response.json());
        setOffline(false);
      } catch {
        if (!abort.signal.aborted) setOffline(true);
      }
    }, 250);
    return () => { window.clearTimeout(timer); abort.abort(); };
  }, [source, contract, records, asOf]);

  const marks = new Map(result?.lines.map((l) => [l.line, l.issues.length ? "bad" as const : "good" as const]));
  const failed = result?.lines.filter((l) => l.issues.length) ?? [];
  const breaking = result?.changes.filter((c) => c.breaking).length ?? 0;

  return (
    <div className="workbench">
      <div className="bar">
        <div className="files" role="tablist">
          {Object.entries(SOURCES).map(([id, title]) => (
            <button key={id} role="tab" aria-selected={source === id} className={source === id ? "on" : ""} onClick={() => setSource(id)}>{title}</button>
          ))}
        </div>
        <button onClick={() => setRound(round + 1)}>Reset sample</button>
      </div>
      <div className="panes">
        <section>
          <header><h2>Contract</h2><code>contracts/{source}.schema.json</code></header>
          <Editor label="Contract schema" value={contract} onChange={setContract} marks={new Map()} />
          <div className="output">
            <h3 className={result?.error || breaking ? "bad" : "good"}>
              {offline ? "API unreachable" : result?.error ? "Contract does not parse" : breaking ? `Pull request check fails: ${breaking} breaking change${breaking > 1 ? "s" : ""}` : "Pull request check passes"}
            </h3>
            {result?.error && <p>{result.error}</p>}
            <ul>
              {result?.changes.map((c, i) => (
                <li key={i} className={c.breaking ? "bad" : "good"}><b>{c.breaking ? "breaking" : "safe"}</b><code>{c.field || "contract"}</code>{c.message}</li>
              ))}
            </ul>
            {result && !result.error && !result.changes.length && <p>Edit the contract to see how the change compares with the published version.</p>}
          </div>
        </section>
        <section>
          <header><h2>Records</h2><code>one JSON event per line, paste your own</code></header>
          <Editor label="Records" value={records} onChange={setRecords} marks={marks} jump={jump} />
          <div className="output">
            <h3 className={failed.length ? "bad" : "good"}>
              {!result || result.error ? "Waiting for a valid contract" : `${result.lines.length - failed.length} of ${result.lines.length} records pass`}
            </h3>
            <ul>
              {failed.flatMap((l) => l.issues.map((issue, i) => (
                <li key={`${l.line}-${i}`} className="bad">
                  <button onClick={() => setJump({ line: l.line, at: Date.now() })}>
                    <b>line {l.line}</b><em>{KINDS[issue.kind] ?? "Invalid JSON"}</em><code>{issue.field}</code>{issue.detail}
                  </button>
                </li>
              )))}
            </ul>
          </div>
        </section>
      </div>
    </div>
  );
}
