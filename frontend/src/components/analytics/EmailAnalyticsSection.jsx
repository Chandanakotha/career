// Cold Email Analytics — contact/delivery counts, success & failure rates, and
// the daily-send and status charts.
import {
  Mail, Send, MailX, Clock, RefreshCw, CheckCircle2, AlertTriangle, PieChart, CalendarDays,
} from "lucide-react"
import StatCard from "@/components/dashboard/StatCard"
import ChartCard from "@/components/dashboard/ChartCard"
import BarChart from "@/components/dashboard/charts/BarChart"
import DonutChart from "@/components/dashboard/charts/DonutChart"
import SectionHeading from "@/components/analytics/SectionHeading"
import EmptyState from "@/components/common/EmptyState"

const STATUS_COLORS = {
  Sent: "var(--color-success)",
  Failed: "var(--color-error)",
  Pending: "var(--color-warning)",
}

export const EmailAnalyticsSection = ({ emails }) => {
  const e = emails || {}
  const donut = (e.status_distribution || []).map((d) => ({
    ...d,
    color: STATUS_COLORS[d.label] || "var(--color-primary)",
  }))

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={Mail}
        title="Cold Email Analytics"
        description="How your outreach campaigns are delivering."
      />

      {!e.has_data ? (
        <EmptyState
          title="No outreach yet"
          description="Import contacts and run a campaign to see delivery analytics."
          type="emails"
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-7">
            <StatCard title="Total Contacts" value={e.total_contacts ?? 0} icon={Mail} tone="primary" />
            <StatCard title="Emails Sent" value={e.emails_sent ?? 0} icon={Send} tone="success" />
            <StatCard title="Emails Failed" value={e.emails_failed ?? 0} icon={MailX} tone="error" />
            <StatCard title="Pending" value={e.pending_emails ?? 0} icon={Clock} tone="warning" />
            <StatCard title="Retry Runs" value={e.retry_count ?? 0} icon={RefreshCw} tone="primary" />
            <StatCard title="Success Rate" value={`${e.success_rate ?? 0}%`} icon={CheckCircle2} tone="success" />
            <StatCard title="Failure Rate" value={`${e.failure_rate ?? 0}%`} icon={AlertTriangle} tone="error" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <ChartCard
              title="Daily Emails Sent"
              description="Successful sends per day."
              icon={CalendarDays}
            >
              <BarChart data={e.daily_sent || []} color="var(--color-success)" emptyMessage="No emails sent yet." />
            </ChartCard>
            <ChartCard
              title="Email Status Distribution"
              description="Sent, failed and still-pending contacts."
              icon={PieChart}
            >
              <DonutChart data={donut} emptyMessage="No email activity yet." />
            </ChartCard>
          </div>
        </>
      )}
    </section>
  )
}

export default EmailAnalyticsSection
