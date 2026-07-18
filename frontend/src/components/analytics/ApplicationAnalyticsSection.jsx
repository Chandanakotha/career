// Application Analytics — status counts, conversion rates, and the status /
// monthly / interview-progress charts.
import {
  Briefcase, Clock, ClipboardCheck, Users, Award, CheckCircle2,
  XCircle, Undo2, PieChart, CalendarRange, Filter,
} from "lucide-react"
import StatCard from "@/components/dashboard/StatCard"
import ChartCard from "@/components/dashboard/ChartCard"
import BarChart from "@/components/dashboard/charts/BarChart"
import DonutChart from "@/components/dashboard/charts/DonutChart"
import HorizontalBarChart from "@/components/analytics/charts/HorizontalBarChart"
import SectionHeading from "@/components/analytics/SectionHeading"
import EmptyState from "@/components/common/EmptyState"
import { Card, CardContent } from "@/components/ui/Card"

// Status colours for the distribution donut, keyed by the backend's group labels.
const STATUS_COLORS = {
  Applied: "var(--color-primary)",
  Waiting: "var(--color-warning)",
  Assessment: "var(--color-primary)",
  Interview: "var(--color-success)",
  Offer: "var(--color-success)",
  Selected: "var(--color-success)",
  Rejected: "var(--color-error)",
  Withdrawn: "var(--color-muted-foreground)",
  "On Hold": "var(--color-muted-foreground)",
}

const RATES = [
  { key: "response_rate", label: "Response Rate", hint: "of applications got a reply" },
  { key: "interview_rate", label: "Interview Rate", hint: "reached an interview" },
  { key: "offer_rate", label: "Offer Rate", hint: "received an offer" },
  { key: "selection_rate", label: "Selection Rate", hint: "ended in selection" },
]

export const ApplicationAnalyticsSection = ({ applications }) => {
  const a = applications || {}

  const donut = (a.status_distribution || [])
    .filter((d) => (d.value || 0) > 0)
    .map((d) => ({ ...d, color: STATUS_COLORS[d.label] || "var(--color-primary)" }))

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={Briefcase}
        title="Application Analytics"
        description="Where your applications stand and how they convert."
      />

      {!a.has_data ? (
        <EmptyState
          title="No applications yet"
          description="Track your first application to see status breakdowns and conversion rates."
          type="applications"
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-8">
            <StatCard title="Total" value={a.total ?? 0} icon={Briefcase} tone="primary" />
            <StatCard title="Waiting" value={a.waiting ?? 0} icon={Clock} tone="warning" />
            <StatCard title="Assessments" value={a.assessments ?? 0} icon={ClipboardCheck} tone="primary" />
            <StatCard title="Interviews" value={a.interviews ?? 0} icon={Users} tone="success" />
            <StatCard title="Offers" value={a.offers ?? 0} icon={Award} tone="success" />
            <StatCard title="Selected" value={a.selected ?? 0} icon={CheckCircle2} tone="success" />
            <StatCard title="Rejected" value={a.rejected ?? 0} icon={XCircle} tone="error" />
            <StatCard title="Withdrawn" value={a.withdrawn ?? 0} icon={Undo2} tone="primary" />
          </div>

          {/* Conversion rates */}
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {RATES.map((r) => (
              <Card key={r.key} className="border border-border/80">
                <CardContent className="space-y-1 p-4">
                  <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                    {r.label}
                  </span>
                  <span className="block text-xl font-bold tabular-nums text-foreground">
                    {a[r.key] ?? 0}%
                  </span>
                  <span className="block text-[9px] text-muted-foreground/80">{r.hint}</span>
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <ChartCard
              title="Status Distribution"
              description="Applications by current stage."
              icon={PieChart}
            >
              <DonutChart data={donut} emptyMessage="No applications yet." />
            </ChartCard>
            <ChartCard
              title="Monthly Applications"
              description="How many applications you sent each month."
              icon={CalendarRange}
            >
              <BarChart data={a.monthly || []} emptyMessage="No applications yet." />
            </ChartCard>
            <ChartCard
              title="Interview Progress"
              description="Applications currently at each pipeline stage."
              icon={Filter}
            >
              <HorizontalBarChart
                data={a.funnel || []}
                color="var(--color-success)"
                emptyMessage="No pipeline activity yet."
              />
            </ChartCard>
          </div>
        </>
      )}
    </section>
  )
}

export default ApplicationAnalyticsSection
