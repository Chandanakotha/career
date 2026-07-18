// Displays the result of a contact import.
import { CheckCircle2, RefreshCw, SkipForward, XCircle, FileSpreadsheet } from "lucide-react"

function Stat({ icon: Icon, label, value, accent }) {
  return (
    <div className="flex items-center gap-2 rounded-lg border border-border/50 bg-card/50 p-2.5">
      <Icon className={`h-4 w-4 shrink-0 ${accent}`} />
      <div>
        <p className="text-sm font-bold leading-none text-foreground">{value}</p>
        <p className="mt-0.5 text-[10px] text-muted-foreground/70">{label}</p>
      </div>
    </div>
  )
}

export const ImportSummaryCard = ({ summary }) => {
  if (!summary) return null
  const updated = (summary.updated || 0) + (summary.replaced || 0)
  return (
    <div className="space-y-3 rounded-lg border border-border bg-secondary/20 p-3">
      <p className="flex items-center gap-2 text-xs font-semibold text-foreground">
        <FileSpreadsheet className="h-4 w-4 text-primary" /> Import Summary — {summary.total_records} record(s)
      </p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Stat icon={CheckCircle2} label="Imported" value={summary.imported} accent="text-success" />
        <Stat icon={RefreshCw} label="Updated" value={updated} accent="text-primary" />
        <Stat icon={SkipForward} label="Duplicates Skipped" value={summary.duplicates_skipped} accent="text-warning" />
        <Stat icon={XCircle} label="Invalid" value={summary.invalid_records} accent="text-error" />
      </div>
      {summary.errors?.length > 0 && (
        <details className="text-xs">
          <summary className="cursor-pointer text-muted-foreground/80">View {summary.errors.length} issue(s)</summary>
          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-muted-foreground/70">
            {summary.errors.slice(0, 10).map((e, i) => <li key={i}>{e}</li>)}
          </ul>
        </details>
      )}
    </div>
  )
}

export default ImportSummaryCard
