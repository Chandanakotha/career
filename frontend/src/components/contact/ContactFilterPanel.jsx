// Status filter chips + sort select for the contact list.
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { CONTACT_FILTER_STATUSES } from "@/constants/api"
import { cn } from "@/lib/utils"

const SORTS = [
  { value: "newest", label: "Newest" },
  { value: "oldest", label: "Oldest" },
  { value: "name_az", label: "Name A–Z" },
  { value: "company_az", label: "Company A–Z" },
  { value: "title_az", label: "Job Title A–Z" },
]

export const ContactFilterPanel = ({ status, onStatusChange, sort, onSortChange }) => (
  <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
    <div className="flex flex-wrap gap-1.5">
      {CONTACT_FILTER_STATUSES.map((s) => (
        <button
          key={s}
          type="button"
          onClick={() => onStatusChange(s)}
          className={cn(
            "rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
            status === s
              ? "border-primary/40 bg-primary/10 text-primary"
              : "border-border/60 text-muted-foreground hover:bg-muted/40"
          )}
        >
          {s}
        </button>
      ))}
    </div>
    <div className="flex items-center gap-2 shrink-0">
      <span className="text-xs text-muted-foreground/70">Sort</span>
      <Select value={sort} onValueChange={onSortChange}>
        <SelectTrigger className="h-9 w-[150px]"><SelectValue /></SelectTrigger>
        <SelectContent>
          {SORTS.map((s) => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  </div>
)

export default ContactFilterPanel
