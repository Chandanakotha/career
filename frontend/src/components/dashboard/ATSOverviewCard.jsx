// ATS Overview — latest vs previous score, trend and last scan date, driven by
// the aggregated dashboard payload (no self-fetch).
import { Link } from "react-router-dom"
import { TrendingUp, TrendingDown, Minus, ArrowRight, ShieldCheck } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import { formatDate } from "@/lib/helpers"
import { reportColor } from "@/utils/scoreCalculator"

export const ATSOverviewCard = ({ ats }) => {
  const hasScore = ats?.has_active_resume && ats?.latest_score != null

  if (!hasScore) {
    const message = !ats?.has_active_resume
      ? "Upload and activate a resume to see your ATS score."
      : "Run an ATS check on your active resume to see your score."
    return (
      <Card className="h-full">
        <CardHeader>
          <CardTitle className="text-sm">ATS Overview</CardTitle>
          <CardDescription>Based on your active resume.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border/60 bg-card/30 p-5 text-center">
            <ShieldCheck className="mb-2 h-6 w-6 text-primary" />
            <p className="mb-3 text-xs text-muted-foreground/80">{message}</p>
            <Link to="/ats-checker" className="text-xs font-semibold text-primary hover:underline">
              Go to ATS Checker →
            </Link>
          </div>
        </CardContent>
      </Card>
    )
  }

  const { hex, ring } = reportColor({ score: ats.latest_score, grade_color: undefined })
  const trend = ats.trend
  const TrendIcon = trend == null || trend === 0 ? Minus : trend > 0 ? TrendingUp : TrendingDown
  const trendColor = trend == null || trend === 0 ? "text-muted-foreground" : trend > 0 ? "text-success" : "text-error"
  const trendText = trend == null ? "No prior report" : trend === 0 ? "No change" : `${trend > 0 ? "+" : ""}${trend} pts`

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm flex items-center justify-between">
          <span>ATS Overview</span>
          <span className="text-xl font-bold" style={{ color: hex }}>{ats.latest_score}%</span>
        </CardTitle>
        <CardDescription>
          {ats.grade ? `${ats.grade} · ` : ""}{ats.resume_name}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="h-2 w-full overflow-hidden rounded-full border border-border/20 bg-secondary">
          <div className="h-full rounded-full transition-all duration-500" style={{ width: `${ats.latest_score}%`, backgroundColor: ring }} />
        </div>

        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg border border-border/50 bg-secondary/30 p-2.5">
            <span className="block text-[10px] text-muted-foreground">Latest</span>
            <span className="mt-0.5 block text-sm font-bold text-foreground">{ats.latest_score}%</span>
          </div>
          <div className="rounded-lg border border-border/50 bg-secondary/30 p-2.5">
            <span className="block text-[10px] text-muted-foreground">Previous</span>
            <span className="mt-0.5 block text-sm font-bold text-foreground">
              {ats.previous_score != null ? `${ats.previous_score}%` : "—"}
            </span>
          </div>
          <div className="rounded-lg border border-border/50 bg-secondary/30 p-2.5">
            <span className="block text-[10px] text-muted-foreground">Trend</span>
            <span className={`mt-0.5 flex items-center justify-center gap-0.5 text-sm font-bold ${trendColor}`}>
              <TrendIcon className="h-3.5 w-3.5" />
            </span>
          </div>
        </div>

        <div className="flex items-center justify-between text-[11px] text-muted-foreground/70">
          <span>{trendText}</span>
          <span>Last scan: {formatDate(ats.last_scan_date)}</span>
        </div>

        <Link
          to="/ats-checker"
          className="flex items-center justify-center gap-1 rounded-lg border border-border/60 py-2 text-xs font-semibold text-primary hover:bg-primary/5"
        >
          View ATS Report <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </CardContent>
    </Card>
  )
}

export default ATSOverviewCard
