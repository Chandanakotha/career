// Dependency-free SVG line/area chart for the ATS score trend.
// Accepts `[{date, score}]` (chronological) and draws a smooth trend line.
const WIDTH = 300
const HEIGHT = 90
const PAD = 8

export const Sparkline = ({ points = [], color = "var(--color-primary)", emptyMessage = "No ATS history yet." }) => {
  const values = points.map((p) => p.score ?? 0)

  if (values.length === 0) {
    return (
      <div className="flex h-24 items-center justify-center text-xs text-muted-foreground/60">
        {emptyMessage}
      </div>
    )
  }

  // A single point can't draw a line — show it as a centered dot with its value.
  if (values.length === 1) {
    return (
      <div className="flex h-24 flex-col items-center justify-center gap-1">
        <span className="text-2xl font-bold" style={{ color }}>{values[0]}%</span>
        <span className="text-[10px] text-muted-foreground/60">Single ATS report</span>
      </div>
    )
  }

  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const stepX = (WIDTH - PAD * 2) / (values.length - 1)

  const coords = values.map((v, i) => {
    const x = PAD + i * stepX
    const y = PAD + (1 - (v - min) / range) * (HEIGHT - PAD * 2)
    return [x, y]
  })

  const line = coords.map(([x, y], i) => `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`).join(" ")
  const area = `${line} L ${coords[coords.length - 1][0].toFixed(1)} ${HEIGHT - PAD} L ${coords[0][0].toFixed(1)} ${HEIGHT - PAD} Z`

  return (
    <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="h-24 w-full" preserveAspectRatio="none">
      <defs>
        <linearGradient id="spark-fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.25" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={area} fill="url(#spark-fill)" />
      <path d={line} fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      {coords.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={i === coords.length - 1 ? 3.5 : 2} fill={color} />
      ))}
    </svg>
  )
}

export default Sparkline
