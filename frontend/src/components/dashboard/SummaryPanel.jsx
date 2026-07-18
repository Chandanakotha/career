// A compact grid of metric cells, e.g. `[{ label, value, tone }]`.
import { cn } from "@/lib/utils"

const TONES = {
  default: "text-foreground",
  primary: "text-primary",
  success: "text-success",
  warning: "text-warning",
  error: "text-error",
}

// Static class map — Tailwind can't detect dynamically-built class names.
const COLS = {
  2: "grid-cols-2",
  3: "grid-cols-3",
  4: "grid-cols-4",
}

export const SummaryPanel = ({ items = [], columns = 3 }) => {
  return (
    <div className={cn("grid gap-2 text-center", COLS[columns] || COLS[3])}>
      {items.map((item, i) => (
        <div key={i} className="rounded-lg border border-border/50 bg-secondary/30 p-2.5">
          <span className="block text-[10px] text-muted-foreground">{item.label}</span>
          <span className={cn("mt-0.5 block text-sm font-bold tabular-nums", TONES[item.tone] || TONES.default)}>
            {item.value}
          </span>
        </div>
      ))}
    </div>
  )
}

export default SummaryPanel
