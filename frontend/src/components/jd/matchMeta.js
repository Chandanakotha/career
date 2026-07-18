// Match-score presentation: maps a 0-100 match score to a colour + recommendation
// label. Colours reuse the shared score palette (same thresholds as ATS scoring).
import { colorForKey } from "@/utils/scoreCalculator"

const GRAY = { hex: "#9CA3AF", ring: "#9CA3AF", soft: "rgba(156,163,175,0.14)", text: "text-[#9CA3AF]" }

export function matchColorKey(score) {
  if (score >= 90) return "green"
  if (score >= 80) return "light-green"
  if (score >= 70) return "yellow"
  if (score >= 60) return "orange"
  return "red"
}

// Default recommendation label from a score (backend usually supplies its own).
export function recommendationLabel(score) {
  if (score >= 90) return "Highly Recommended"
  if (score >= 80) return "Recommended"
  if (score >= 70) return "Consider Applying"
  if (score >= 60) return "Apply Only If Interested"
  return "Not Recommended"
}

// Returns colours + label for a match block (or null when unmatched).
export function matchMeta(match) {
  if (!match || match.match_score == null) {
    return { color: GRAY, label: "Not matched", score: null }
  }
  const recommendation = match.recommendation || recommendationLabel(match.match_score)
  const color =
    recommendation === "Cannot Assess" ? GRAY : colorForKey(matchColorKey(match.match_score))
  return { color, label: recommendation, score: match.match_score }
}
