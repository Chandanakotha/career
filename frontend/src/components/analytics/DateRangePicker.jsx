// Date range picker for the analytics filters. Uses native date inputs (no date
// library is in the project) and enforces the one hard rule the backend also
// enforces — start cannot be after end — via input bounds, so the impossible
// range is unpickable rather than merely rejected.
import { Input } from "@/components/ui/Input"

export const DateRangePicker = ({ startDate = "", endDate = "", onChange, disabled }) => {
  return (
    <div className="grid grid-cols-2 gap-3">
      <div className="space-y-1.5">
        <label htmlFor="analytics-start-date" className="text-[11px] font-semibold text-foreground">
          From
        </label>
        <Input
          id="analytics-start-date"
          type="date"
          value={startDate}
          max={endDate || undefined}
          disabled={disabled}
          onChange={(e) => onChange?.("start_date", e.target.value)}
          className="h-9 text-xs"
        />
      </div>
      <div className="space-y-1.5">
        <label htmlFor="analytics-end-date" className="text-[11px] font-semibold text-foreground">
          To
        </label>
        <Input
          id="analytics-end-date"
          type="date"
          value={endDate}
          min={startDate || undefined}
          disabled={disabled}
          onChange={(e) => onChange?.("end_date", e.target.value)}
          className="h-9 text-xs"
        />
      </div>
    </div>
  )
}

export default DateRangePicker
