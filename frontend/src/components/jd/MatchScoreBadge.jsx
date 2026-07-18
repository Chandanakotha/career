// Match score badge — a coloured pill showing the 0-100 match score.
import { matchMeta } from "./matchMeta"

export const MatchScoreBadge = ({ match, size = "md" }) => {
  const { color, score } = matchMeta(match)
  if (score == null) {
    return <span className="text-xs font-medium text-muted-foreground/60">—</span>
  }
  const dims = size === "lg" ? "h-11 w-11 text-base" : "h-9 w-9 text-sm"
  return (
    <span
      className={`inline-flex items-center justify-center rounded-lg font-bold ${dims}`}
      style={{ color: color.hex, backgroundColor: color.soft }}
      title={`Match score: ${score}/100`}
    >
      {score}
    </span>
  )
}

export default MatchScoreBadge
