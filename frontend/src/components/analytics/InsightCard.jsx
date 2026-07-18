// A single data-driven insight. The backend only emits an insight when the
// figures support it, so this component just renders what it is given — it never
// derives or infers anything itself.
import { TrendingUp, Info, AlertTriangle } from "lucide-react"
import { Card, CardContent } from "@/components/ui/Card"
import { cn } from "@/lib/utils"

const TONES = {
  positive: { icon: TrendingUp, wrap: "bg-success/10 text-success border-success/20", ring: "border-success/20" },
  warning: { icon: AlertTriangle, wrap: "bg-warning/10 text-warning border-warning/20", ring: "border-warning/20" },
  neutral: { icon: Info, wrap: "bg-primary/10 text-primary border-primary/20", ring: "border-border/80" },
}

export const InsightCard = ({ insight }) => {
  if (!insight) return null
  const tone = TONES[insight.type] || TONES.neutral
  const Icon = tone.icon

  return (
    <Card className={cn("border", tone.ring)}>
      <CardContent className="flex gap-3 p-4">
        <div className={cn("flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border", tone.wrap)}>
          <Icon className="h-4 w-4" />
        </div>
        <div className="min-w-0 space-y-1">
          <p className="text-xs font-bold text-foreground">{insight.title}</p>
          <p className="text-[11px] leading-relaxed text-muted-foreground/85">{insight.message}</p>
        </div>
      </CardContent>
    </Card>
  )
}

export default InsightCard
