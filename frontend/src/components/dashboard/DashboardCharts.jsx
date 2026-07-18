// The four dashboard charts, built from real aggregated data:
// application status, ATS score trend, JD match distribution, email status.
import { BarChart3, LineChart, PieChart, Send } from "lucide-react"
import ChartCard from "./ChartCard"
import BarChart from "./charts/BarChart"
import Sparkline from "./charts/Sparkline"
import DonutChart from "./charts/DonutChart"

export const DashboardCharts = ({ charts = {} }) => {
  const c = charts || {}
  const emailData = (c.email_campaign_status || []).map((d) => ({
    ...d,
    color:
      d.label === "Sent" ? "var(--color-success)"
      : d.label === "Failed" ? "var(--color-error)"
      : "var(--color-warning)",
  }))

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <ChartCard title="Application Status" description="Applications by pipeline stage" icon={BarChart3}>
        <BarChart data={c.application_status || []} emptyMessage="No applications yet." />
      </ChartCard>

      <ChartCard title="ATS Score Trend" description="Your active resume over time" icon={LineChart}>
        <Sparkline points={c.ats_trend || []} />
      </ChartCard>

      <ChartCard title="JD Match Distribution" description="Match scores across job descriptions" icon={PieChart}>
        <BarChart data={c.jd_match_distribution || []} color="var(--color-success)" emptyMessage="No matches yet." />
      </ChartCard>

      <ChartCard title="Email Campaign Status" description="Contacts by send outcome" icon={Send}>
        <DonutChart data={emailData} emptyMessage="No contacts yet." />
      </ChartCard>
    </div>
  )
}

export default DashboardCharts
