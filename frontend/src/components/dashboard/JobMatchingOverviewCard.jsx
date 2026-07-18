// Job Matching Overview — highest/average match, recommended vs needs-improvement
// counts, and the top matched jobs. Driven by the aggregated dashboard payload.
import { Link, useNavigate } from "react-router-dom"
import { ArrowUpRight, ArrowRight, Target } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import { Badge } from "@/components/ui/Badge"
import SummaryPanel from "./SummaryPanel"

function scoreVariant(score) {
  if (score >= 80) return "success"
  if (score >= 60) return "warning"
  return "error"
}

export const JobMatchingOverviewCard = ({ jobs }) => {
  const navigate = useNavigate()
  const j = jobs || {}
  const hasMatches = (j.matched_count || 0) > 0

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm flex items-center justify-between">
          <span className="flex items-center gap-2"><Target className="h-4 w-4 text-primary" /> Job Matching</span>
          {j.has_active_resume && j.active_resume_name && (
            <span className="rounded-full border border-primary/20 bg-primary/10 px-2 py-0.5 text-[10px] font-semibold text-primary">
              {j.active_resume_name}
            </span>
          )}
        </CardTitle>
        <CardDescription>How your resume matches saved job descriptions.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <SummaryPanel
          columns={2}
          items={[
            { label: "Highest Match", value: j.highest != null ? `${j.highest}%` : "—", tone: "success" },
            { label: "Average Match", value: j.average != null ? `${j.average}%` : "—", tone: "primary" },
            { label: "Recommended", value: j.recommended_count ?? 0, tone: "success" },
            { label: "Needs Improvement", value: j.not_recommended_count ?? 0, tone: "warning" },
          ]}
        />

        {hasMatches ? (
          <div className="space-y-2">
            {(j.top_matches || []).slice(0, 3).map((m) => (
              <button
                key={m.id}
                onClick={() => navigate(`/jd-matching/${m.id}`)}
                className="group flex w-full items-center justify-between rounded-lg border border-border bg-secondary/20 p-2.5 text-left transition-all hover:border-primary/20 hover:bg-secondary/40 cursor-pointer"
              >
                <div className="min-w-0 text-xs">
                  <p className="flex items-center gap-1 truncate font-semibold text-foreground group-hover:text-primary">
                    {m.job_title}
                    <ArrowUpRight className="h-3 w-3 opacity-0 transition-opacity group-hover:opacity-100" />
                  </p>
                  <p className="mt-0.5 truncate text-muted-foreground/70">{m.company_name}</p>
                </div>
                <Badge variant={scoreVariant(m.match_score)} className="shrink-0 text-[10px] font-bold">
                  {m.match_score}%
                </Badge>
              </button>
            ))}
          </div>
        ) : (
          <p className="py-2 text-center text-xs text-muted-foreground/60">
            No matches yet. Upload job descriptions and run a match.
          </p>
        )}

        <Link
          to="/jd-matching"
          className="flex items-center justify-center gap-1 rounded-lg border border-border/60 py-2 text-xs font-semibold text-primary hover:bg-primary/5"
        >
          View All Matches <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </CardContent>
    </Card>
  )
}

export default JobMatchingOverviewCard
