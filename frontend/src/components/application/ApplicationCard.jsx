// Stacked application card for narrow screens.
import { ExternalLink, Copy, Trash2, FileSearch, Pencil, CalendarDays } from "lucide-react"
import { Card, CardContent } from "@/components/ui/Card"
import { formatDate } from "@/lib/helpers"
import StatusBadge from "./StatusBadge"
import MatchScoreBadge from "@/components/jd/MatchScoreBadge"

export const ApplicationCard = ({ application: a, onView, onAnalyze, onCopyLink, onDelete }) => (
  <Card>
    <CardContent className="p-4">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-foreground">{a.job_title || "—"}</p>
          <p className="truncate text-xs text-muted-foreground/70">{a.company_name || "—"}</p>
        </div>
        <MatchScoreBadge match={a.match_score != null ? { match_score: a.match_score } : null} />
      </div>
      <div className="mt-2 flex items-center gap-2">
        <StatusBadge status={a.status} />
        <span className="flex items-center gap-1 text-[11px] text-muted-foreground/60">
          <CalendarDays className="h-3 w-3" /> {formatDate(a.applied_date)}
        </span>
      </div>
      <div className="mt-3 flex items-center gap-1 border-t border-border/40 pt-3">
        {a.jd_id && (
          <button type="button" onClick={() => onAnalyze(a.jd_id)} className="inline-flex h-8 items-center gap-1 rounded-md px-2 text-xs text-primary hover:bg-primary/10 cursor-pointer">
            <FileSearch className="h-3.5 w-3.5" /> Analysis
          </button>
        )}
        <button type="button" onClick={() => onView(a)} className="inline-flex h-8 items-center gap-1 rounded-md px-2 text-xs text-muted-foreground hover:bg-muted cursor-pointer">
          <Pencil className="h-3.5 w-3.5" /> Edit
        </button>
        {a.job_link && (
          <>
            <button type="button" onClick={() => window.open(a.job_link, "_blank", "noopener")} className="inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground hover:bg-muted cursor-pointer" title="Open link">
              <ExternalLink className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => onCopyLink(a.job_link)} className="inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground hover:bg-muted cursor-pointer" title="Copy link">
              <Copy className="h-4 w-4" />
            </button>
          </>
        )}
        <button type="button" onClick={() => onDelete(a)} className="ml-auto inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground hover:bg-error/10 hover:text-error cursor-pointer" title="Delete">
          <Trash2 className="h-4 w-4" />
        </button>
      </div>
    </CardContent>
  </Card>
)

export default ApplicationCard
