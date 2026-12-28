import { COLORS, KINDS, type IssueRow } from "./api";

export default function Reports({ issues }: { issues: IssueRow[] }) {
  const max = Math.max(1, ...issues.map((i) => i.occurrences));
  return (
    <section className="panel">
      <header className="section">
        <h2>Issues by field</h2>
        <div className="chips">
          {["quality_by_source", "quality_by_minute", "issue_summary"].map((v) => (
            <a key={v} href={`/api/export/${v}.csv`} download>{v}.csv</a>
          ))}
        </div>
      </header>
      {issues.length === 0 && <p className="empty">No issues recorded.</p>}
      <ul className="bars">
        {[...issues].sort((a, b) => b.occurrences - a.occurrences).map((i) => (
          <li key={i.source + i.kind + i.field}>
            <span><code>{i.field}</code>{KINDS[i.kind]}</span>
            <span className="track"><i style={{ width: `${(i.occurrences / max) * 100}%`, background: COLORS[i.source] }} /></span>
            <b>{i.occurrences}</b>
          </li>
        ))}
      </ul>
    </section>
  );
}
