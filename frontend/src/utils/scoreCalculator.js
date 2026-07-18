// ATS score presentation helpers (Stage 7).
// The backend is the source of truth for the score, grade and colour key; these
// helpers map that colour key to concrete theme values for the UI and provide a
// safe client-side fallback if a report is missing its grade metadata.

// Colour key -> hex + tailwind text/bg classes. Keys match the backend
// (green / light-green / yellow / orange / red).
export const SCORE_COLORS = {
  green: { hex: "#22C55E", text: "text-[#22C55E]", ring: "#22C55E", soft: "rgba(34,197,94,0.12)" },
  "light-green": { hex: "#84CC16", text: "text-[#84CC16]", ring: "#84CC16", soft: "rgba(132,204,22,0.12)" },
  yellow: { hex: "#EAB308", text: "text-[#EAB308]", ring: "#EAB308", soft: "rgba(234,179,8,0.12)" },
  orange: { hex: "#F97316", text: "text-[#F97316]", ring: "#F97316", soft: "rgba(249,115,22,0.12)" },
  red: { hex: "#EF4444", text: "text-[#EF4444]", ring: "#EF4444", soft: "rgba(239,68,68,0.12)" },
}

// Score bands mirror the backend (used only as a fallback / for the dashboard).
export function gradeForScore(score) {
  if (score >= 90) return { grade: "Excellent", color: "green", interpretation: "Excellent ATS Compatibility" }
  if (score >= 80) return { grade: "Very Good", color: "light-green", interpretation: "Very Good ATS Compatibility" }
  if (score >= 70) return { grade: "Good", color: "yellow", interpretation: "Good ATS Compatibility" }
  if (score >= 60) return { grade: "Needs Improvement", color: "orange", interpretation: "Needs Improvement" }
  return { grade: "Poor", color: "red", interpretation: "Poor ATS Compatibility" }
}

export function colorForKey(key) {
  return SCORE_COLORS[key] || SCORE_COLORS.red
}

// Resolve a report's colour, deriving from the score if the key is absent.
export function reportColor(report) {
  const key = report?.grade_color || gradeForScore(report?.score ?? 0).color
  return colorForKey(key)
}
