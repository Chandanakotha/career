// Filter + sort controls for the JD results. Filters by score band /
// recommendation; sorts by score, recency, company or title.
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { cn } from "@/lib/utils"

const FILTERS = [
  { value: "all", label: "All" },
  { value: "90", label: "90+" },
  { value: "80", label: "80+" },
  { value: "70", label: "70+" },
  { value: "60", label: "60+" },
  { value: "below60", label: "Below 60" },
  { value: "recommended", label: "Recommended" },
  { value: "not_recommended", label: "Not Recommended" },
]

const SORTS = [
  { value: "score_desc", label: "Highest Score" },
  { value: "score_asc", label: "Lowest Score" },
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "company", label: "Company Name" },
  { value: "title", label: "Job Title" },
]

export const JobFilterPanel = ({ filter, onFilterChange, sort, onSortChange }) => {
  return (
    <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
      <div className="flex flex-wrap gap-1.5">
        {FILTERS.map((f) => (
          <button
            key={f.value}
            type="button"
            onClick={() => onFilterChange(f.value)}
            className={cn(
              "rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
              filter === f.value
                ? "border-primary/40 bg-primary/10 text-primary"
                : "border-border/60 text-muted-foreground hover:bg-muted/40"
            )}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="flex items-center gap-2 shrink-0">
        <span className="text-xs text-muted-foreground/70">Sort</span>
        <Select value={sort} onValueChange={onSortChange}>
          <SelectTrigger className="h-9 w-[160px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {SORTS.map((s) => (
              <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
    </div>
  )
}

export default JobFilterPanel
