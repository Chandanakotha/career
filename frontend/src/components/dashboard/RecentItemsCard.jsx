// Recent Items — quick access to the latest record from each module.
import { useNavigate } from "react-router-dom"
import { FileText, ShieldCheck, Briefcase, ClipboardList, Mail, ChevronRight } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import { formatDate } from "@/lib/helpers"

export const RecentItemsCard = ({ recentItems = {} }) => {
  const navigate = useNavigate()
  const r = recentItems || {}

  const rows = [
    r.latest_resume && {
      icon: FileText, label: "Latest Resume", value: r.latest_resume.name,
      date: r.latest_resume.created_at, path: r.latest_resume.path,
    },
    r.latest_ats_report && {
      icon: ShieldCheck, label: "Latest ATS Report", value: `${r.latest_ats_report.score}% · ${r.latest_ats_report.grade}`,
      date: r.latest_ats_report.created_at, path: r.latest_ats_report.path,
    },
    r.latest_job_description && {
      icon: Briefcase, label: "Latest Job Description", value: `${r.latest_job_description.job_title} · ${r.latest_job_description.company_name}`,
      date: r.latest_job_description.created_at, path: r.latest_job_description.path,
    },
    r.latest_application && {
      icon: ClipboardList, label: "Latest Application", value: `${r.latest_application.job_title} · ${r.latest_application.status}`,
      date: r.latest_application.created_at, path: r.latest_application.path,
    },
    r.latest_campaign && {
      icon: Mail, label: "Latest Campaign", value: `${r.latest_campaign.sent} sent · ${r.latest_campaign.status}`,
      date: r.latest_campaign.created_at, path: r.latest_campaign.path,
    },
  ].filter(Boolean)

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm">Recent Items</CardTitle>
        <CardDescription>Jump back into your latest records.</CardDescription>
      </CardHeader>
      <CardContent>
        {rows.length === 0 ? (
          <p className="py-4 text-center text-xs text-muted-foreground/60">Nothing here yet.</p>
        ) : (
          <div className="divide-y divide-border/30">
            {rows.map((row, i) => {
              const Icon = row.icon
              return (
                <button
                  key={i}
                  onClick={() => navigate(row.path)}
                  className="group flex w-full items-center gap-3 py-2.5 text-left first:pt-0 last:pb-0 cursor-pointer"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border/60 bg-secondary/40 text-primary">
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1 text-xs">
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-muted-foreground/60">{row.label}</p>
                    <p className="truncate font-medium text-foreground group-hover:text-primary">{row.value}</p>
                  </div>
                  <span className="hidden shrink-0 text-[10px] text-muted-foreground/60 sm:inline">{formatDate(row.date)}</span>
                  <ChevronRight className="h-3.5 w-3.5 shrink-0 text-muted-foreground/40 group-hover:text-foreground" />
                </button>
              )
            })}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default RecentItemsCard
