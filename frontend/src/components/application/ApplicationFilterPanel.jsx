// Filter + sort controls: status-group chips, a date range, and a sort select.
// Filters combine (they're all sent to the server together).
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { Input } from "@/components/ui/Input"
import { APPLICATION_FILTER_GROUPS } from "@/constants/api"
import { cn } from "@/lib/utils"

const SORTS = [
  { value: "newest", label: "Newest First" },
  { value: "oldest", label: "Oldest First" },
  { value: "company_az", label: "Company A–Z" },
  { value: "company_za", label: "Company Z–A" },
  { value: "title_az", label: "Job Title A–Z" },
  { value: "score_desc", label: "Highest Match" },
  { value: "score_asc", label: "Lowest Match" },
]

export const ApplicationFilterPanel = ({
  status, onStatusChange, sort, onSortChange, dateFrom, dateTo, onDateFrom, onDateTo,
}) => {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {APPLICATION_FILTER_GROUPS.map((g) => (
          <button
            key={g}
            type="button"
            onClick={() => onStatusChange(g)}
            className={cn(
              "rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
              status === g
                ? "border-primary/40 bg-primary/10 text-primary"
                : "border-border/60 text-muted-foreground hover:bg-muted/40"
            )}
          >
            {g}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground/70">From</span>
          <Input type="date" value={dateFrom} onChange={(e) => onDateFrom(e.target.value)} className="h-9 w-[150px]" />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground/70">To</span>
          <Input type="date" value={dateTo} onChange={(e) => onDateTo(e.target.value)} className="h-9 w-[150px]" />
        </div>
        <div className="ml-auto flex items-center gap-2">
          <span className="text-xs text-muted-foreground/70">Sort</span>
          <Select value={sort} onValueChange={onSortChange}>
            <SelectTrigger className="h-9 w-[160px]"><SelectValue /></SelectTrigger>
            <SelectContent>
              {SORTS.map((s) => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  )
}

export default ApplicationFilterPanel
