// Category-wise score breakdown: one card per scoring category with a progress
// bar coloured by how well that category scored.
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"

const BAND_COLOR = {
  excellent: "#22C55E",
  good: "#84CC16",
  fair: "#F97316",
  poor: "#EF4444",
}

function CategoryCard({ item }) {
  const color = BAND_COLOR[item.status] || "#84CC16"
  return (
    <div className="rounded-lg border border-border/50 bg-card/50 p-3">
      <div className="flex items-baseline justify-between gap-2">
        <p className="text-xs font-semibold text-foreground">{item.category}</p>
        <p className="text-xs font-bold text-foreground whitespace-nowrap">
          {item.earned}
          <span className="text-muted-foreground/60">/{item.weight}</span>
        </p>
      </div>
      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-secondary">
        <div
          className="h-full rounded-full"
          style={{
            width: `${item.percentage}%`,
            backgroundColor: color,
            transition: "width 600ms ease",
          }}
        />
      </div>
    </div>
  )
}

export const ScoreBreakdown = ({ breakdown = [] }) => {
  if (!breakdown.length) return null
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm">Score Breakdown</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid gap-2.5 sm:grid-cols-2">
          {breakdown.map((item) => (
            <CategoryCard key={item.category} item={item} />
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

export default ScoreBreakdown
