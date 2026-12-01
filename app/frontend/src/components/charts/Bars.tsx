export default function Bars({ items, target = 80 }: { items: { label: string; sub?: string; value: number }[]; target?: number }) {
  return (
    <div className="bars">
      {items.map(it => (
        <div key={it.label} className="bar-row" title={`${it.label}: ${it.value}%`}>
          <span className="bar-label"><code>{it.label}</code> <span className="muted small">{it.sub}</span></span>
          <div className="bar-track">
            <div className={"bar-fill " + (it.value >= target ? "hi" : it.value >= 40 ? "mid" : "lo")} style={{ width: `${it.value}%` }} />
            <div className="bar-target" style={{ left: `${target}%` }} />
          </div>
          <span className="bar-val">{it.value}%</span>
        </div>
      ))}
    </div>
  );
}
