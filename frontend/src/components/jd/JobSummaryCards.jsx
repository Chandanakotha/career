// Summary cards for the JD match results: total JDs, highest / lowest / average
// match, and recommended / not-recommended counts.
import { Briefcase, TrendingUp, TrendingDown, BarChart3, ThumbsUp, ThumbsDown } from "lucide-react"

function StatCard({ icon: Icon, label, value, accent }) {
  return (
    <div className="rounded-lg border border-border/60 bg-card p-3">
      <div className="flex items-center gap-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-secondary">
          <Icon className={`h-4 w-4 ${accent || "text-primary"}`} />
        </div>
        <div>
          <p className="text-base font-bold leading-none text-foreground">{value}</p>
          <p className="mt-1 text-[11px] font-medium text-muted-foreground/70">{label}</p>
        </div>
      </div>
    </div>
  )
}

export const JobSummaryCards = ({ summary }) => {
  const s = summary || {}
  const dash = (v) => (v == null ? "—" : v)
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      <StatCard icon={Briefcase} label="Job Descriptions" value={s.total_jds ?? 0} />
      <StatCard icon={TrendingUp} label="Highest Match" value={dash(s.highest)} accent="text-success" />
      <StatCard icon={TrendingDown} label="Lowest Match" value={dash(s.lowest)} accent="text-error" />
      <StatCard icon={BarChart3} label="Average Match" value={dash(s.average)} accent="text-primary" />
      <StatCard icon={ThumbsUp} label="Recommended" value={s.recommended_count ?? 0} accent="text-success" />
      <StatCard icon={ThumbsDown} label="Not Recommended" value={s.not_recommended_count ?? 0} accent="text-error" />
    </div>
  )
}

export default JobSummaryCards
