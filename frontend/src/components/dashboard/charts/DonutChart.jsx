// Dependency-free SVG donut chart. Renders `[{label, value, color}]` with a
// centered total and a compact legend. Used for email campaign status.
const SIZE = 120
const STROKE = 16
const RADIUS = (SIZE - STROKE) / 2
const CIRCUMFERENCE = 2 * Math.PI * RADIUS

export const DonutChart = ({ data = [], emptyMessage = "No data yet." }) => {
  const total = data.reduce((sum, d) => sum + (d.value || 0), 0)

  if (total === 0) {
    return (
      <div className="flex h-32 items-center justify-center text-xs text-muted-foreground/60">
        {emptyMessage}
      </div>
    )
  }

  // Prefix-sum offsets without mutating render-scoped state (n is tiny).
  const active = data.filter((d) => (d.value || 0) > 0)
  const dashes = active.map((d) => (d.value / total) * CIRCUMFERENCE)
  const segments = active.map((d, i) => ({
    color: d.color,
    dasharray: `${dashes[i]} ${CIRCUMFERENCE - dashes[i]}`,
    dashoffset: -dashes.slice(0, i).reduce((a, b) => a + b, 0),
  }))

  return (
    <div className="flex items-center gap-4">
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} className="h-28 w-28 shrink-0 -rotate-90">
        <circle cx={SIZE / 2} cy={SIZE / 2} r={RADIUS} fill="none" stroke="var(--color-border)" strokeWidth={STROKE} opacity="0.3" />
        {segments.map((s, i) => (
          <circle
            key={i}
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            fill="none"
            stroke={s.color}
            strokeWidth={STROKE}
            strokeDasharray={s.dasharray}
            strokeDashoffset={s.dashoffset}
            className="transition-all duration-500"
          />
        ))}
        <text x="50%" y="50%" className="rotate-90" textAnchor="middle" dominantBaseline="central"
              style={{ transformOrigin: "center", fontSize: "22px", fontWeight: 700, fill: "var(--color-foreground)" }}>
          {total}
        </text>
      </svg>
      <div className="space-y-1.5">
        {data.map((d, i) => (
          <div key={i} className="flex items-center gap-2 text-xs">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: d.color }} />
            <span className="text-muted-foreground/80">{d.label}</span>
            <span className="ml-auto font-semibold text-foreground tabular-nums">{d.value || 0}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default DonutChart
