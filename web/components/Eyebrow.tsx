/** The small line above a page title: a label, then figures as neat pills instead of «a · b · c». */
export function Eyebrow({ label, stats = [] }: { label: string; stats?: [string | number, string][] }) {
  return (
    <p className="eyebrow eb">
      <span className="eb-label">{label}</span>
      {stats.map(([n, t]) => <span className="eb-stat" key={t}><b>{n}</b> {t}</span>)}
    </p>
  );
}
