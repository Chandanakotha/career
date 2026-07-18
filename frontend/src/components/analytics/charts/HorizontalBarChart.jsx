// Dependency-free horizontal bar chart. The dashboard's vertical BarChart can't
// carry long category names (company names, pipeline stages), so analytics uses
// this for company-wise match scores and the interview funnel.
// Accepts `[{label, value, sub}]`; `max` defaults to the largest value.
import { cn } from "@/lib/utils"

export const HorizontalBarChart = ({
  data = [],
  max,
  color = "var(--color-primary)",
  suffix = "",
  className,
  emptyMessage = "No data yet.",
}) => {
  const ceiling = Math.max(1, max ?? Math.max(...data.map((d) => d.value || 0), 0))
  const hasData = data.some((d) => (d.value || 0) > 0)

  if (!hasData) {
    return (
      <div className="flex h-32 items-center justify-center text-xs text-muted-foreground/60">
        {emptyMessage}
      </div>
    )
  }

  return (
    <div className={cn("space-y-2.5", className)}>
      {data.map((d, i) => {
        const value = d.value || 0
        const pct = Math.round((value / ceiling) * 100)
        return (
          <div key={i} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-[11px]">
              <span className="truncate font-medium text-foreground/90" title={d.label}>
                {d.label}
              </span>
              <span className="shrink-0 tabular-nums font-semibold text-foreground">
                {value}
                {suffix}
                {d.sub != null && (
                  <span className="ml-1 font-normal text-muted-foreground/70">{d.sub}</span>
                )}
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{
                  width: `${Math.max(pct, 2)}%`,
                  backgroundColor: color,
                  opacity: 0.45 + (pct / 100) * 0.55,
                }}
                title={`${d.label}: ${value}${suffix}`}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}

export default HorizontalBarChart
