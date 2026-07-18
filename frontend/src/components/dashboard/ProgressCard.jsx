// A labelled progress bar with an optional value caption. Reuses the shared
// Progress primitive so styling stays consistent with the rest of the app.
import { Progress } from "@/components/ui/Progress"

export const ProgressCard = ({ label, value = 0, caption }) => {
  const pct = Math.max(0, Math.min(100, Math.round(value)))
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-foreground">{label}</span>
        <span className="font-semibold text-muted-foreground tabular-nums">{caption ?? `${pct}%`}</span>
      </div>
      <Progress value={pct} />
    </div>
  )
}

export default ProgressCard
