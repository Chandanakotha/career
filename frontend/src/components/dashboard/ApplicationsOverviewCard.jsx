// Applications Overview — status-group counts + recent applications, driven by
// the aggregated dashboard payload.
import { Link } from "react-router-dom"
import { ArrowRight, ClipboardList, ChevronRight } from "lucide-react"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card"
import { Badge } from "@/components/ui/Badge"
import { formatDate } from "@/lib/helpers"

function statusVariant(status) {
  const s = (status || "").toLowerCase()
  if (s.includes("offer") || s.includes("selected")) return "success"
  if (s.includes("reject") || s.includes("withdraw")) return "error"
  if (s.includes("interview") || s.includes("assessment")) return "warning"
  return "secondary"
}

export const ApplicationsOverviewCard = ({ applications }) => {
  const a = applications || {}
  const groups = [
    { label: "Applied", value: a.applied ?? 0 },
    { label: "Waiting", value: a.waiting ?? 0 },
    { label: "Assessments", value: a.assessments ?? 0 },
    { label: "Interviews", value: a.interviews ?? 0 },
    { label: "Offers", value: a.offers ?? 0 },
    { label: "Selected", value: a.selected ?? 0 },
    { label: "Rejected", value: a.rejected ?? 0 },
  ]
  const recent = a.recent || []

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle className="text-sm flex items-center justify-between">
          <span className="flex items-center gap-2"><ClipboardList className="h-4 w-4 text-primary" /> Applications</span>
          <Badge variant="outline" className="text-[10px]">{a.total ?? 0} Total</Badge>
        </CardTitle>
        <CardDescription>Your pipeline at a glance · {a.response_rate ?? 0}% response rate.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-4 gap-2 text-center sm:grid-cols-7">
          {groups.map((g) => (
            <div key={g.label} className="rounded-lg border border-border/50 bg-secondary/30 p-2">
              <span className="block text-sm font-bold text-foreground tabular-nums">{g.value}</span>
              <span className="mt-0.5 block truncate text-[9px] text-muted-foreground/70" title={g.label}>{g.label}</span>
            </div>
          ))}
        </div>

        {recent.length > 0 ? (
          <div className="divide-y divide-border/30">
            {recent.map((app) => (
              <div key={app.id} className="flex items-center justify-between py-2 first:pt-0 last:pb-0">
                <div className="min-w-0 text-xs">
                  <p className="truncate font-semibold text-foreground">{app.company_name}</p>
                  <p className="mt-0.5 truncate text-muted-foreground/70">{app.job_title}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2.5">
                  <Badge variant={statusVariant(app.status)} className="text-[9px] font-bold uppercase">{app.status}</Badge>
                  <span className="hidden text-[10px] text-muted-foreground/60 sm:inline">{formatDate(app.applied_date)}</span>
                  <ChevronRight className="h-3.5 w-3.5 text-muted-foreground/40" />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="py-2 text-center text-xs text-muted-foreground/60">No applications tracked yet.</p>
        )}

        <Link
          to="/applications"
          className="flex items-center justify-center gap-1 rounded-lg border border-border/60 py-2 text-xs font-semibold text-primary hover:bg-primary/5"
        >
          Open Application Tracker <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </CardContent>
    </Card>
  )
}

export default ApplicationsOverviewCard
