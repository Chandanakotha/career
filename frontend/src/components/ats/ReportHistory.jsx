// Report history — previous scored reports for the resume. Selecting an entry
// loads it into the results view; the current report is highlighted.
import { History, Clock } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { colorForKey, gradeForScore } from "@/utils/scoreCalculator"
import { cn } from "@/lib/utils"

function formatDate(iso) {
  if (!iso) return "—"
  const d = new Date(iso)
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) +
    " · " + d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })
}

export const ReportHistory = ({ history = [], currentReportId, onSelect }) => {
  if (!history.length) return null
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm">
          <History className="h-4 w-4 text-muted-foreground" /> Report History
          <span className="text-xs font-normal text-muted-foreground/60">{history.length}</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-1.5">
        {history.map((item) => {
          const key = item.grade_color || gradeForScore(item.score).color
          const { hex, soft } = colorForKey(key)
          const active = item.report_id === currentReportId
          return (
            <button
              key={item.report_id}
              type="button"
              onClick={() => onSelect?.(item.report_id)}
              className={cn(
                "flex w-full items-center gap-3 rounded-lg border p-2.5 text-left transition-colors cursor-pointer",
                active ? "border-primary/40 bg-primary/5" : "border-border/40 hover:bg-muted/40"
              )}
            >
              <span
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-sm font-bold"
                style={{ color: hex, backgroundColor: soft }}
              >
                {item.score}
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-semibold text-foreground">{item.grade}</p>
                <p className="flex items-center gap-1 text-[11px] text-muted-foreground/70">
                  <Clock className="h-3 w-3" /> {formatDate(item.generated_at)}
                </p>
              </div>
              {active && <span className="text-[10px] font-semibold text-primary">Viewing</span>}
            </button>
          )
        })}
      </CardContent>
    </Card>
  )
}

export default ReportHistory
