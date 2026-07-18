// Comparison — current vs previous across ATS reports, resumes, application
// volume and email campaigns.
//
// Note: the backend computes comparisons over *all* of your data rather than the
// filtered slice (comparing "latest vs previous" only means something against
// the full history), so this section is labelled as unfiltered to avoid implying
// the filter drawer changes it.
import { GitCompareArrows } from "lucide-react"
import TrendCard from "@/components/analytics/TrendCard"
import SectionHeading from "@/components/analytics/SectionHeading"
import { Badge } from "@/components/ui/Badge"

export const ComparisonView = ({ comparison }) => {
  const c = comparison || {}
  const ats = c.ats || {}
  const resume = c.resume || {}
  const apps = c.applications || {}
  const email = c.email || {}

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={GitCompareArrows}
        title="Comparison"
        description="How your latest results compare with what came before."
      >
        <Badge variant="outline" className="text-[10px]">Across all data</Badge>
      </SectionHeading>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
        <TrendCard
          title="ATS Report"
          current={ats.current}
          previous={ats.previous}
          change={ats.change}
          suffix="%"
          currentLabel="Latest report"
          previousLabel="Previous"
          emptyMessage="No ATS reports yet."
        />
        <TrendCard
          title="Resume"
          current={resume.current_score}
          previous={resume.previous_score}
          change={resume.change}
          suffix="%"
          currentLabel={resume.current_resume || "Active resume"}
          previousLabel={resume.previous_resume || "Previous resume"}
          emptyMessage="Score a second resume to compare."
        />
        <TrendCard
          title="Application Growth"
          current={apps.current_month}
          previous={apps.previous_month}
          change={apps.change}
          currentLabel="This month"
          previousLabel="Last month"
          emptyMessage="No applications yet."
        />
        <TrendCard
          title="Email Campaign"
          current={email.current?.success_rate}
          previous={email.previous?.success_rate}
          change={email.success_rate_change}
          suffix="%"
          currentLabel="Latest campaign"
          previousLabel="Previous"
          emptyMessage="No campaigns run yet."
        />
      </div>
    </section>
  )
}

export default ComparisonView
