// JD Match Analytics — match score summary, distribution and company-wise averages.
import {
  Target, ArrowUpWideNarrow, ArrowDownWideNarrow, Sigma,
  ThumbsUp, ThumbsDown, Building2,
} from "lucide-react"
import StatCard from "@/components/dashboard/StatCard"
import ChartCard from "@/components/dashboard/ChartCard"
import BarChart from "@/components/dashboard/charts/BarChart"
import HorizontalBarChart from "@/components/analytics/charts/HorizontalBarChart"
import SectionHeading from "@/components/analytics/SectionHeading"
import EmptyState from "@/components/common/EmptyState"

const dash = (v, suffix = "") => (v === null || v === undefined ? "—" : `${v}${suffix}`)

export const JobMatchAnalyticsSection = ({ jobs }) => {
  const j = jobs || {}
  const companies = (j.company_scores || []).map((c) => ({
    label: c.company,
    value: c.average,
    sub: `· ${c.count} JD${c.count === 1 ? "" : "s"}`,
  }))

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={Target}
        title="JD Match Analytics"
        description="How well your active resume matches the job descriptions you've analysed."
      />

      {!j.has_data ? (
        <EmptyState
          title="No job matches yet"
          description="Upload a job description and run a match to see how well your resume fits."
          type="applications"
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
            <StatCard title="JDs Analyzed" value={j.total_analyzed ?? 0} icon={Target} tone="primary" />
            <StatCard title="Highest Match" value={dash(j.highest_score, "%")} icon={ArrowUpWideNarrow} tone="success" />
            <StatCard title="Lowest Match" value={dash(j.lowest_score, "%")} icon={ArrowDownWideNarrow} tone="warning" />
            <StatCard title="Average Match" value={dash(j.average_score, "%")} icon={Sigma} tone="primary" />
            <StatCard title="Recommended" value={j.recommended_jobs ?? 0} sub="80% and above" icon={ThumbsUp} tone="success" />
            <StatCard title="Not Recommended" value={j.not_recommended_jobs ?? 0} sub="below 60%" icon={ThumbsDown} tone="error" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <ChartCard
              title="Match Score Distribution"
              description="How many job descriptions fall into each match band."
              icon={Sigma}
            >
              <BarChart data={j.distribution || []} color="var(--color-success)" emptyMessage="No matches yet." />
            </ChartCard>
            <ChartCard
              title="Company-wise Match Scores"
              description="Average match score per company (most-analysed first)."
              icon={Building2}
            >
              <HorizontalBarChart
                data={companies}
                max={100}
                suffix="%"
                color="var(--color-success)"
                emptyMessage="No company matches yet."
              />
            </ChartCard>
          </div>
        </>
      )}
    </section>
  )
}

export default JobMatchAnalyticsSection
