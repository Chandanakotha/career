// ATS Analytics — score summary, history line and score distribution.
// Every figure is handed down from /api/analytics; nothing is derived here.
import {
  Gauge, TrendingUp, TrendingDown, Minus, ArrowDownWideNarrow,
  ArrowUpWideNarrow, Sigma, History,
} from "lucide-react"
import StatCard from "@/components/dashboard/StatCard"
import ChartCard from "@/components/dashboard/ChartCard"
import Sparkline from "@/components/dashboard/charts/Sparkline"
import BarChart from "@/components/dashboard/charts/BarChart"
import SectionHeading from "@/components/analytics/SectionHeading"
import EmptyState from "@/components/common/EmptyState"

const dash = (v, suffix = "") => (v === null || v === undefined ? "—" : `${v}${suffix}`)

export const ATSAnalyticsSection = ({ ats }) => {
  const a = ats || {}
  const trend = a.score_trend
  const trendIcon = trend == null || trend === 0 ? Minus : trend > 0 ? TrendingUp : TrendingDown
  const trendTone = trend == null || trend === 0 ? "primary" : trend > 0 ? "success" : "error"

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={Gauge}
        title="ATS Analytics"
        description="How your resume's ATS compatibility has moved over time."
      />

      {!a.has_data ? (
        <EmptyState
          title="No ATS analyses yet"
          description="Run an ATS check on your resume to start building score history."
          type="resume"
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
            <StatCard title="Current Score" value={dash(a.current_score, "%")} sub={a.grade || undefined} icon={Gauge} tone="primary" />
            <StatCard title="Highest" value={dash(a.highest_score, "%")} icon={ArrowUpWideNarrow} tone="success" />
            <StatCard title="Lowest" value={dash(a.lowest_score, "%")} icon={ArrowDownWideNarrow} tone="warning" />
            <StatCard title="Average" value={dash(a.average_score, "%")} icon={Sigma} tone="primary" />
            <StatCard
              title="Score Trend"
              value={trend == null ? "—" : `${trend > 0 ? "+" : ""}${trend}`}
              sub="vs previous analysis"
              icon={trendIcon}
              tone={trendTone}
            />
            <StatCard title="Total Analyses" value={a.total_analyses ?? 0} icon={History} tone="primary" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <ChartCard
              title="Score Trend"
              description="Your ATS score across each analysis, oldest to newest."
              icon={TrendingUp}
            >
              <Sparkline points={a.history || []} emptyMessage="No ATS history yet." />
            </ChartCard>
            <ChartCard
              title="Score Distribution"
              description="How many analyses landed in each score band."
              icon={Sigma}
            >
              <BarChart data={a.distribution || []} emptyMessage="No ATS scores yet." />
            </ChartCard>
          </div>
        </>
      )}
    </section>
  )
}

export default ATSAnalyticsSection
