// Dependency-free SVG line chart for the analytics trend series.
// Unlike the dashboard's Sparkline (a bare shape), this one carries x-axis
// labels and a value axis, because the trend section lets the user switch the
// bucket period and the labels are what make the switch legible.
// Accepts `[{label, value}]` in chronological order.
const WIDTH = 640
const HEIGHT = 190
const PAD_L = 34
const PAD_R = 12
const PAD_T = 14
const PAD_B = 30
const MAX_LABELS = 8

export const TrendLineChart = ({
  data = [],
  color = "var(--color-primary)",
  suffix = "",
  emptyMessage = "No data in this period yet.",
}) => {
  if (data.length === 0) {
    return (
      <div className="flex h-44 items-center justify-center text-xs text-muted-foreground/60">
        {emptyMessage}
      </div>
    )
  }

  const values = data.map((d) => d.value ?? 0)
  const rawMax = Math.max(...values)
  const rawMin = Math.min(...values)
  // Baseline at zero unless the series sits well above it, so small wobbles in a
  // high series aren't exaggerated into cliffs.
  const max = rawMax === rawMin ? rawMax + 1 : rawMax
  const min = rawMin > 0 && rawMax - rawMin < rawMax * 0.5 ? Math.max(0, rawMin - (max - rawMin) * 0.2) : 0
  const range = max - min || 1

  const plotW = WIDTH - PAD_L - PAD_R
  const plotH = HEIGHT - PAD_T - PAD_B
  const stepX = data.length > 1 ? plotW / (data.length - 1) : 0

  const coords = values.map((v, i) => {
    const x = PAD_L + (data.length > 1 ? i * stepX : plotW / 2)
    const y = PAD_T + (1 - (v - min) / range) * plotH
    return [x, y]
  })

  const line = coords.map(([x, y], i) => `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`).join(" ")
  const area =
    coords.length > 1
      ? `${line} L ${coords[coords.length - 1][0].toFixed(1)} ${PAD_T + plotH} L ${coords[0][0].toFixed(1)} ${PAD_T + plotH} Z`
      : null

  // Thin the x labels so dense (daily) series stay readable.
  const every = Math.max(1, Math.ceil(data.length / MAX_LABELS))
  const gridId = `trend-fill-${suffix || "v"}`

  return (
    <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="h-44 w-full" role="img">
      <defs>
        <linearGradient id={gridId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.22" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>

      {/* horizontal gridlines + value axis */}
      {[0, 0.5, 1].map((t) => {
        const y = PAD_T + t * plotH
        const value = Math.round(max - t * range)
        return (
          <g key={t}>
            <line
              x1={PAD_L} y1={y} x2={WIDTH - PAD_R} y2={y}
              stroke="var(--color-border)" strokeWidth="0.8" opacity="0.5"
            />
            <text
              x={PAD_L - 6} y={y} textAnchor="end" dominantBaseline="middle"
              style={{ fontSize: "9px", fill: "var(--color-muted-foreground)" }}
            >
              {value}
            </text>
          </g>
        )
      })}

      {area && <path d={area} fill={`url(#${gridId})`} />}
      <path d={line} fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />

      {coords.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={i === coords.length - 1 ? 3.5 : 2.2} fill={color}>
          <title>{`${data[i].label}: ${values[i]}${suffix}`}</title>
        </circle>
      ))}

      {data.map((d, i) =>
        i % every === 0 || i === data.length - 1 ? (
          <text
            key={i}
            x={coords[i][0]}
            y={HEIGHT - 10}
            textAnchor="middle"
            style={{ fontSize: "9px", fill: "var(--color-muted-foreground)" }}
          >
            {d.label}
          </text>
        ) : null
      )}
    </svg>
  )
}

export default TrendLineChart
