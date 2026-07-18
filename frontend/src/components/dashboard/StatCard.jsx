// Single statistic tile. Optionally navigates on click.
import { useNavigate } from "react-router-dom"
import { Card, CardContent } from "@/components/ui/Card"
import { cn } from "@/lib/utils"

const TONES = {
  primary: "bg-primary/10 text-primary border border-primary/20",
  success: "bg-success/10 text-success border border-success/20",
  warning: "bg-warning/10 text-warning border border-warning/20",
  error: "bg-error/10 text-error border border-error/20",
}

export const StatCard = ({ title, value, sub, icon: Icon, tone = "primary", to }) => {
  const navigate = useNavigate()
  const clickable = Boolean(to)

  return (
    <Card
      onClick={clickable ? () => navigate(to) : undefined}
      className={cn("border border-border/80", clickable && "cursor-pointer hover:border-primary/30")}
    >
      <CardContent className="flex items-center justify-between p-4 select-none">
        <div className="min-w-0 space-y-1">
          <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground truncate">
            {title}
          </span>
          <span className="block text-xl font-bold text-foreground tabular-nums">{value}</span>
          {sub != null && (
            <span className="block text-[9px] font-medium text-muted-foreground/80 truncate">{sub}</span>
          )}
        </div>
        {Icon && (
          <div className={cn("flex h-10 w-10 shrink-0 items-center justify-center rounded-xl shadow-sm", TONES[tone] || TONES.primary)}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default StatCard
