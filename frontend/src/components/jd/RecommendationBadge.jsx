// Recommendation badge — the evidence-based recommendation label, coloured by
// the match band.
import { matchMeta } from "./matchMeta"

export const RecommendationBadge = ({ match }) => {
  const { color, label } = matchMeta(match)
  return (
    <span
      className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap"
      style={{ color: color.hex, backgroundColor: color.soft }}
    >
      {label}
    </span>
  )
}

export default RecommendationBadge
