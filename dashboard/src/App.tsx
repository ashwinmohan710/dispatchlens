import { useState } from "react";
import type { Overview } from "./api";
import Pipeline from "./Pipeline";
import Quarantine from "./Quarantine";
import Reports from "./Reports";
import Trend from "./Trend";
import Workbench from "./Workbench";
import { usePoll } from "./usePoll";

export default function App() {
  const [tab, setTab] = useState(location.hash.slice(1) || "workbench");
  const { data, error } = usePoll<Overview>("/api/overview");
  const sources = data?.sources ?? [];
  const total = sources.reduce((n, s) => n + s.records, 0);
  const passed = sources.reduce((n, s) => n + (s.records * (s.pass_rate ?? 0)) / 100, 0);
  const broken = sources.filter((s) => s.status === "failing" || s.status === "stale").length;

  return (
    <>
      <nav>
        <strong><i />DispatchLens</strong>
        {["workbench", "monitor", "reports"].map((t) => (
          <button key={t} className={tab === t ? "on" : ""} onClick={() => { setTab(t); location.hash = t; }}>
            {t[0].toUpperCase() + t.slice(1)}
          </button>
        ))}
        <span>Air cargo data contracts</span>
      </nav>
      {tab === "workbench" ? <Workbench /> : <>
      <header className={`hero ${broken ? "alert" : ""}`}>
        <div>
          <h1>{error ? "API unreachable" : broken ? `${broken} feed${broken > 1 ? "s" : ""} breaking contract` : "All feeds meeting contract"}</h1>
          <p>Booking, warehouse and flight manifest events, validated as they arrive.</p>
        </div>
        <dl>
          <div><dt>Records checked</dt><dd>{total.toLocaleString()}</dd></div>
          <div><dt>Pass rate</dt><dd>{total ? `${((passed / total) * 100).toFixed(1)}%` : "-"}</dd></div>
          <div><dt>Quarantined</dt><dd>{Math.round(total - passed).toLocaleString()}</dd></div>
        </dl>
      </header>
      <main>
        {tab !== "reports" ? (
          <>
            <Pipeline sources={sources} />
            <Trend points={data?.trend ?? []} sources={sources} />
            <Quarantine sources={sources} />
          </>
        ) : (
          <Reports issues={data?.issues ?? []} />
        )}
      </main>
      </>}
    </>
  );
}
