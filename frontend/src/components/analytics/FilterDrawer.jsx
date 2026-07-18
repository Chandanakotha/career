// Analytics filter drawer. Holds a *draft* of the filters and only lifts them on
// Apply, so a half-typed company name doesn't refetch the whole page on every
// keystroke. One filter set drives every section, matching the backend, which
// threads the same AnalyticsFilters through all of them.
//
// The form is a child that only mounts while the drawer is open, so it seeds its
// draft from the applied filters on every open without needing an effect to
// re-sync it.
import { useState } from "react"
import { SlidersHorizontal, RotateCcw } from "lucide-react"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { Separator } from "@/components/ui/Separator"
import DateRangePicker from "@/components/analytics/DateRangePicker"
import { EMPTY_FILTERS, countActiveFilters } from "@/lib/analyticsFilters"
import {
  ANALYTICS_SCORE_FLOORS,
  APPLICATION_FILTER_GROUPS,
  CONTACT_FILTER_STATUSES,
} from "@/constants/api"

const FilterForm = ({ initial, onApply, onReset }) => {
  const [draft, setDraft] = useState(initial)
  const set = (key, value) => setDraft((d) => ({ ...d, [key]: value }))
  const activeCount = countActiveFilters(draft)

  return (
    <>
      <div className="space-y-4 py-1">
        <div className="space-y-1.5">
          <span className="text-[11px] font-semibold text-foreground">Date range</span>
          <DateRangePicker startDate={draft.start_date} endDate={draft.end_date} onChange={set} />
        </div>

        <Separator />

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label htmlFor="filter-company" className="text-[11px] font-semibold text-foreground">
              Company
            </label>
            <Input
              id="filter-company"
              value={draft.company}
              placeholder="e.g. Acme"
              onChange={(e) => set("company", e.target.value)}
              className="h-9 text-xs"
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="filter-title" className="text-[11px] font-semibold text-foreground">
              Job title
            </label>
            <Input
              id="filter-title"
              value={draft.job_title}
              placeholder="e.g. Backend"
              onChange={(e) => set("job_title", e.target.value)}
              className="h-9 text-xs"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <span className="text-[11px] font-semibold text-foreground">Application status</span>
          <Select value={draft.status} onValueChange={(v) => set("status", v)}>
            <SelectTrigger className="h-9 w-full text-xs">
              <SelectValue placeholder="All statuses" />
            </SelectTrigger>
            <SelectContent>
              {APPLICATION_FILTER_GROUPS.map((s) => (
                <SelectItem key={s} value={s}>{s}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <span className="text-[11px] font-semibold text-foreground">JD match score</span>
            <Select value={draft.min_match} onValueChange={(v) => set("min_match", v)}>
              <SelectTrigger className="h-9 w-full text-xs">
                <SelectValue placeholder="Any score" />
              </SelectTrigger>
              <SelectContent>
                {ANALYTICS_SCORE_FLOORS.map((o) => (
                  <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <span className="text-[11px] font-semibold text-foreground">ATS score</span>
            <Select value={draft.min_ats} onValueChange={(v) => set("min_ats", v)}>
              <SelectTrigger className="h-9 w-full text-xs">
                <SelectValue placeholder="Any score" />
              </SelectTrigger>
              <SelectContent>
                {ANALYTICS_SCORE_FLOORS.map((o) => (
                  <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="space-y-1.5">
          <span className="text-[11px] font-semibold text-foreground">Email status</span>
          <Select value={draft.email_status} onValueChange={(v) => set("email_status", v)}>
            <SelectTrigger className="h-9 w-full text-xs">
              <SelectValue placeholder="All email statuses" />
            </SelectTrigger>
            <SelectContent>
              {CONTACT_FILTER_STATUSES.map((s) => (
                <SelectItem key={s} value={s}>{s}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <DialogFooter className="gap-2 sm:gap-0">
        <Button variant="ghost" onClick={onReset} className="cursor-pointer">
          <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
          Reset
        </Button>
        <Button onClick={() => onApply(draft)} className="cursor-pointer">
          Apply{activeCount > 0 ? ` (${activeCount})` : ""}
        </Button>
      </DialogFooter>
    </>
  )
}

export const FilterDrawer = ({ open, onOpenChange, filters, onApply, onReset }) => {
  const apply = (draft) => {
    onApply?.(draft)
    onOpenChange?.(false)
  }

  const reset = () => {
    onReset?.()
    onOpenChange?.(false)
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-sm">
            <SlidersHorizontal className="h-4 w-4 text-primary" />
            Filter analytics
          </DialogTitle>
          <DialogDescription className="text-xs">
            Filters apply to every section — summaries, charts, trends and insights.
          </DialogDescription>
        </DialogHeader>

        {open && (
          <FilterForm initial={filters || EMPTY_FILTERS} onApply={apply} onReset={reset} />
        )}
      </DialogContent>
    </Dialog>
  )
}

export default FilterDrawer
