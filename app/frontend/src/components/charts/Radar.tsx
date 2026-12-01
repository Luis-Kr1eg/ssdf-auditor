type Series = { label: string; values: number[]; color: string; dashed?: boolean };

export default function Radar({ axes, series, size = 300 }: { axes: string[]; series: Series[]; size?: number }) {
  const c = size / 2, r = size / 2 - 40, n = axes.length;
  const pt = (i: number, v: number) => {
    const ang = -Math.PI / 2 + (2 * Math.PI * i) / n;
    return [c + Math.cos(ang) * r * (v / 100), c + Math.sin(ang) * r * (v / 100)];
  };
  const poly = (vals: number[]) => vals.map((v, i) => pt(i, v).join(",")).join(" ");
  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="chart" role="img" aria-label="Radar por grupo do SSDF">
      {[20, 40, 60, 80, 100].map(l => <polygon key={l} points={poly(axes.map(() => l))} className="grid-line" />)}
      {axes.map((a, i) => {
        const [x, y] = pt(i, 100), [lx, ly] = pt(i, 118);
        return <g key={a}><line x1={c} y1={c} x2={x} y2={y} className="grid-line" /><text x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" className="axis-label">{a}</text></g>;
      })}
      {series.map(s => (
        <g key={s.label}>
          <polygon points={poly(s.values)} fill={s.color} fillOpacity={s.dashed ? 0.05 : 0.25} stroke={s.color} strokeWidth={2} strokeDasharray={s.dashed ? "5 4" : undefined} />
          {s.values.map((v, i) => { const [x, y] = pt(i, v); return <circle key={i} cx={x} cy={y} r={3.5} fill={s.color}><title>{`${axes[i]}: ${v}%`}</title></circle>; })}
        </g>
      ))}
      <text x={c} y={c - r * 0.8 - 4} className="tick">80%</text>
    </svg>
  );
}
