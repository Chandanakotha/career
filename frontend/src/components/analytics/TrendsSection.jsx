// Performance Trends — the same three series bucketed daily, weekly, monthly or
// yearly. Switching period refetches only the trends endpoint (the parent owns
// the request), so the rest of the page stays put.
import { TrendingUp, Gauge, Briefcase, Send } from "lucide-react"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/Tabs"
import ChartCard from "@/components/dashboard/ChartCard"
import TrendLineChart from "@/components/analytics/charts/TrendLineChart"
import SectionHeading from "@/components/analytics/SectionHeading"
import EmptyState from "@/components/common/EmptyState"
import { ANALYTICS_PERIODS } from "@/constants/api"
import { cn } from "@/lib/utils"

const LABELS = { daily: "Daily", weekly: "Weekly", monthly: "Monthly", yearly: "Yearly" }

export const TrendsSection = ({ trends, period, onPeriodChange, loading = false }) => {
  const t = trends || {}
  const periods = t.available_periods?.length ? t.available_periods : ANALYTICS_PERIODS

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={TrendingUp}
        title="Performance Trends"
        description="Your ATS scores, applications and outreach over time."
      >
        <Tabs value={period} onValueChange={onPeriodChange}>
          <TabsList className="h-8">
            {periods.map((p) => (
              <TabsTrigger key={p} value={p} className="px-2.5 py-1 text-[11px] cursor-pointer">
                {LABELS[p] || p}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </SectionHeading>

      {!t.has_data ? (
        <EmptyState
          title="No trend data yet"
          description="Trends appear once you have dated activity — ATS scans, applications or emails."
        />
      ) : (
        <div className={cn("grid grid-cols-1 gap-6 lg:grid-cols-3", loading && "opacity-60 transition-opacity")}>
          <ChartCard
            title="ATS Score"
            description="Average score per period."
            icon={Gauge}
          >
            <TrendLineChart
              data={t.ats_scores || []}
              suffix="%"
              emptyMessage="No ATS scans in this period."
            />
          </ChartCard>
          <ChartCard
            title="Applications"
            description="Applications sent per period."
            icon={Briefcase}
          >
            <TrendLineChart
              data={t.applications || []}
              color="var(--color-warning)"
              emptyMessage="No applications in this period."
            />
          </ChartCard>
          <ChartCard
            title="Emails Sent"
            description="Successful sends per period."
            icon={Send}
          >
            <TrendLineChart
              data={t.emails_sent || []}
              color="var(--color-success)"
              emptyMessage="No emails in this period."
            />
          </ChartCard>
        </div>
      )}
    </section>
  )
}

export default TrendsSection
