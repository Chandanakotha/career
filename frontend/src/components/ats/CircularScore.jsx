// Circular ATS score indicator. An SVG ring filled proportionally to the score
// and coloured by the score band (green → red).
import { reportColor } from "@/utils/scoreCalculator"

export const CircularScore = ({ report, size = 148, stroke = 12 }) => {
  const score = Math.max(0, Math.min(100, report?.score ?? 0))
  const { ring, hex } = reportColor(report)

  const radius = (size - stroke) / 2
  const circumference = 2 * Math.PI * radius
  const offset = circumference * (1 - score / 100)

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          strokeWidth={stroke}
          className="stroke-secondary"
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          strokeWidth={stroke}
          stroke={ring}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 700ms ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold leading-none" style={{ color: hex }}>
          {score}
        </span>
        <span className="mt-1 text-[11px] font-medium text-muted-foreground/70">/ 100</span>
      </div>
    </div>
  )
}

export default CircularScore
