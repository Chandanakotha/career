// Vertical timeline for the recent-activity feed. Maps activity `type` to an
// icon + colour and renders newest-first with relative timestamps.
import {
  FileText, ShieldCheck, Briefcase, ClipboardList, RefreshCw, Users, Send, CheckCircle2,
} from "lucide-react"
import { timeAgo } from "@/lib/helpers"

const META = {
  resume_uploaded: { icon: FileText, color: "text-primary" },
  ats_completed: { icon: ShieldCheck, color: "text-success" },
  jd_uploaded: { icon: Briefcase, color: "text-primary" },
  application_added: { icon: ClipboardList, color: "text-success" },
  status_updated: { icon: RefreshCw, color: "text-warning" },
  contact_imported: { icon: Users, color: "text-primary" },
  emails_sent: { icon: Send, color: "text-warning" },
  campaign_completed: { icon: CheckCircle2, color: "text-success" },
}

export const ActivityTimeline = ({ items = [] }) => {
  if (!items.length) {
    return (
      <p className="py-6 text-center text-xs text-muted-foreground/60">No recent activity yet.</p>
    )
  }

  return (
    <div className="relative space-y-4 before:absolute before:left-4 before:top-2 before:bottom-2 before:w-px before:bg-border/30">
      {items.map((act, idx) => {
        const meta = META[act.type] || { icon: CheckCircle2, color: "text-muted-foreground" }
        const Icon = meta.icon
        return (
          <div key={idx} className="relative flex items-start gap-3.5 select-none">
            <div className={`z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border/80 bg-secondary shadow-sm ${meta.color}`}>
              <Icon className="h-4 w-4" />
            </div>
            <div className="min-w-0 pt-1 text-xs">
              <p className="font-medium text-foreground">{act.title}</p>
              {act.description && (
                <p className="mt-0.5 truncate text-muted-foreground/70">{act.description}</p>
              )}
              <p className="mt-0.5 text-[10px] text-muted-foreground/60">{timeAgo(act.timestamp)}</p>
            </div>
          </div>
        )
      })}
    </div>
  )
}

export default ActivityTimeline
