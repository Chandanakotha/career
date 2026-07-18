// Recommendation cards — one per warning/failure with Issue, Reason and How to
// Fix. Failures are flagged more prominently than warnings.
import { AlertTriangle, XCircle } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { cn } from "@/lib/utils"

function RecommendationCard({ rec }) {
  const failed = rec.severity === "failed"
  const Icon = failed ? XCircle : AlertTriangle
  const accent = failed ? "text-error" : "text-warning"
  const border = failed ? "border-error/25 bg-error/5" : "border-warning/25 bg-warning/5"

  return (
    <div className={cn("rounded-lg border p-3", border)}>
      <div className="flex items-start gap-2.5">
        <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", accent)} />
        <div className="min-w-0 flex-1 space-y-1.5">
          <p className="text-sm font-semibold text-foreground">{rec.title}</p>
          {rec.issue && (
            <Row label="Issue" value={rec.issue} />
          )}
          {rec.reason && (
            <Row label="Reason" value={rec.reason} />
          )}
          {rec.fix && (
            <Row label="Fix" value={rec.fix} labelClass={accent} />
          )}
        </div>
      </div>
    </div>
  )
}

function Row({ label, value, labelClass }) {
  return (
    <div className="flex gap-2 text-xs">
      <span className={cn("w-12 shrink-0 font-semibold", labelClass || "text-muted-foreground/70")}>
        {label}
      </span>
      <span className="flex-1 text-muted-foreground/90 break-words">{value}</span>
    </div>
  )
}

export const Recommendations = ({ recommendations = [] }) => {
  if (!recommendations.length) return null
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm">
          Recommendations
          <span className="ml-2 text-xs font-normal text-muted-foreground/60">
            {recommendations.length}
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2.5">
        {recommendations.map((rec, i) => (
          <RecommendationCard key={rec.id || i} rec={rec} />
        ))}
      </CardContent>
    </Card>
  )
}

export default Recommendations
