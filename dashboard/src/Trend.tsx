import { useState } from "react";
import { clock, COLORS, type Source, type TrendPoint } from "./api";

const W = 1000;
const H = 180;
const SPAN = 180_000;

export default function Trend({ points, sources }: { points: TrendPoint[]; sources: Source[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const end = points.length ? Math.max(...points.map((p) => Date.parse(p.bucket))) : Date.now();
  const x = (t: number) => ((t - (end - SPAN)) / SPAN) * W;
  const y = (rate: number) => 8 + (1 - rate / 100) * (H - 16);
  const buckets = [...new Set(points.map((p) => p.bucket))].filter((b) => x(Date.parse(b)) >= 0);
  const picked = hover === null || !buckets.length ? null : buckets.reduce((best, b) => (Math.abs(x(Date.parse(b)) - hover) < Math.abs(x(Date.parse(best)) - hover) ? b : best));

  return (
    <section className="panel">
      <header className="section">
        <h2>Contract pass rate</h2>
        <ul className="legend">
          {sources.map((s) => (
            <li key={s.name}><i style={{ background: COLORS[s.name] }} />{s.title}</li>
          ))}
        </ul>
      </header>
      <div className="chart">
        <div className="yaxis"><span>100%</span><span>50%</span><span>0%</span></div>
        <div
          className="canvas"
          onMouseLeave={() => setHover(null)}
          onMouseMove={(e) => {
            const box = e.currentTarget.getBoundingClientRect();
            setHover(((e.clientX - box.left) / box.width) * W);
          }}
        >
          <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label="Pass rate by feed over three minutes">
            {[0, 50, 100].map((v) => <line key={v} className="grid" x1="0" x2={W} y1={y(v)} y2={y(v)} />)}
            {sources.map((s) => (
              <polyline key={s.name} stroke={COLORS[s.name]} points={points.filter((p) => p.source === s.name && x(Date.parse(p.bucket)) >= 0).map((p) => `${x(Date.parse(p.bucket))},${y(p.pass_rate)}`).join(" ")} />
            ))}
            {picked && <line className="cursor" x1={x(Date.parse(picked))} x2={x(Date.parse(picked))} y1="0" y2={H} />}
          </svg>
          {picked && (
            <div className="tooltip" style={{ left: `${Math.min(82, (x(Date.parse(picked)) / W) * 100)}%` }}>
              <b>{clock(picked)}</b>
              {points.filter((p) => p.bucket === picked).map((p) => (
                <span key={p.source}><i style={{ background: COLORS[p.source] }} />{p.pass_rate}%</span>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
