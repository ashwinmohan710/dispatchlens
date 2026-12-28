import { useEffect, useState } from "react";
import { clock, COLORS, KINDS, type Rejected, type Source } from "./api";
import { usePoll } from "./usePoll";

function Record({ record, close }: { record: Rejected; close: () => void }) {
  const [schema, setSchema] = useState<{ required: string[]; properties: { [k: string]: { type: string } } } | null>(null);
  useEffect(() => {
    fetch(`/api/contracts/${record.source}`).then((r) => r.json()).then(setSchema).catch(() => setSchema(null));
    const escape = (e: KeyboardEvent) => e.key === "Escape" && close();
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, [record.source, close]);

  const bad = new Set(record.issues.map((i) => i.field));
  const fields = [...new Set([...Object.keys(schema?.properties ?? {}), ...Object.keys(record.payload)])];

  return (
    <div className="scrim" onClick={close}>
      <aside className="drawer" role="dialog" aria-label="Rejected record" onClick={(e) => e.stopPropagation()}>
        <header className="section">
          <h2>Record {record.id}</h2>
          <button onClick={close}>Close</button>
        </header>
        <ul className="problems">
          {record.issues.map((i, n) => (
            <li key={n}><b>{KINDS[i.kind]}</b><code>{i.field}</code><span>{i.detail}</span></li>
          ))}
        </ul>
        <table className="diff">
          <thead><tr><th>Field</th><th>Contract</th><th>Received</th></tr></thead>
          <tbody>
            {fields.map((f) => (
              <tr key={f} className={bad.has(f) || (schema && !schema.properties[f]) ? "bad" : ""}>
                <td>{f}</td>
                <td>{schema?.properties[f]?.type ?? "not declared"}</td>
                <td>{f in record.payload ? JSON.stringify(record.payload[f]) : "absent"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </aside>
    </div>
  );
}

export default function Quarantine({ sources }: { sources: Source[] }) {
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState<Rejected | null>(null);
  const { data } = usePoll<Rejected[]>(`/api/quarantine?source=${filter}`);

  return (
    <section className="panel">
      <header className="section">
        <h2>Quarantine</h2>
        <div className="chips">
          {[{ name: "", title: "All feeds" }, ...sources].map((s) => (
            <button key={s.name} className={filter === s.name ? "on" : ""} onClick={() => setFilter(s.name)}>{s.title}</button>
          ))}
        </div>
      </header>
      {data?.length === 0 && <p className="empty">Nothing rejected yet. Break a feed to see how records are caught.</p>}
      <ul className="rows">
        {data?.map((r) => (
          <li key={r.id}>
            <button onClick={() => setSelected(r)}>
              <time>{clock(r.received_at)}</time>
              <span><i style={{ background: COLORS[r.source] }} />{sources.find((s) => s.name === r.source)?.title}</span>
              <b>{KINDS[r.issues[0].kind]}</b>
              <code>{r.issues.map((i) => i.field).join(", ")}</code>
              <em>Inspect</em>
            </button>
          </li>
        ))}
      </ul>
      {selected && <Record record={selected} close={() => setSelected(null)} />}
    </section>
  );
}
