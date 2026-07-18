// Simple dependency-free vertical bar chart. Renders `[{label, value}]` as
// theme-aware bars with value labels. Falls back to an empty message.
import { cn } from "@/lib/utils"

export const BarChart = ({ data = [], color = "var(--color-primary)", className, emptyMessage = "No data yet." }) => {
  const max = Math.max(1, ...data.map((d) => d.value || 0))
  const hasData = data.some((d) => (d.value || 0) > 0)

  if (!hasData) {
    return (
      <div className="flex h-32 items-center justify-center text-xs text-muted-foreground/60">
        {emptyMessage}
      </div>
    )
  }

  return (
    <div className={cn("flex h-36 items-end gap-2", className)}>
      {data.map((d, i) => {
        const pct = Math.round(((d.value || 0) / max) * 100)
        return (
          <div key={i} className="flex flex-1 flex-col items-center gap-1.5 min-w-0">
            <span className="text-[10px] font-bold text-foreground tabular-nums">{d.value || 0}</span>
            <div className="flex w-full flex-1 items-end">
              <div
                className="w-full rounded-t-md transition-all duration-500"
                style={{
                  height: `${Math.max(pct, 3)}%`,
                  backgroundColor: color,
                  opacity: 0.35 + (pct / 100) * 0.65,
                }}
                title={`${d.label}: ${d.value || 0}`}
              />
            </div>
            <span className="w-full truncate text-center text-[9px] text-muted-foreground/70" title={d.label}>
              {d.label}
            </span>
          </div>
        )
      })}
    </div>
  )
}

export default BarChart
