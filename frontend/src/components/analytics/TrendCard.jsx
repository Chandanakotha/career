// Current-vs-previous comparison tile. Renders the delta's direction and tone
// from the sign of `change`; when there is no previous value to compare against
// it says so rather than implying a change of zero.
import { TrendingUp, TrendingDown, Minus } from "lucide-react"
import { Card, CardContent } from "@/components/ui/Card"
import { cn } from "@/lib/utils"

export const TrendCard = ({
  title,
  current,
  previous,
  change,
  suffix = "",
  currentLabel = "Current",
  previousLabel = "Previous",
  // Some metrics are better when they fall — pass false to flip the tone.
  higherIsBetter = true,
  emptyMessage = "Not enough history yet.",
}) => {
  const hasCurrent = current !== null && current !== undefined
  const hasChange = change !== null && change !== undefined

  const direction = !hasChange || change === 0 ? "flat" : change > 0 ? "up" : "down"
  const good = direction === "flat" ? null : (direction === "up") === higherIsBetter
  const Icon = direction === "flat" ? Minus : direction === "up" ? TrendingUp : TrendingDown

  return (
    <Card className="border border-border/80">
      <CardContent className="space-y-2 p-4">
        <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
          {title}
        </span>

        {!hasCurrent ? (
          <p className="text-[11px] text-muted-foreground/70">{emptyMessage}</p>
        ) : (
          <>
            <div className="flex items-baseline gap-2">
              <span className="text-xl font-bold tabular-nums text-foreground">
                {current}
                {suffix}
              </span>
              {hasChange && (
                <span
                  className={cn(
                    "flex items-center gap-0.5 text-[11px] font-semibold tabular-nums",
                    good === null && "text-muted-foreground",
                    good === true && "text-success",
                    good === false && "text-error"
                  )}
                >
                  <Icon className="h-3 w-3" />
                  {change > 0 ? "+" : ""}
                  {change}
                  {suffix}
                </span>
              )}
            </div>
            <p className="text-[10px] text-muted-foreground/70">
              {currentLabel}
              {previous !== null && previous !== undefined ? (
                <>
                  {" · "}
                  {previousLabel}: <span className="tabular-nums">{previous}{suffix}</span>
                </>
              ) : (
                " · no previous value to compare"
              )}
            </p>
          </>
        )}
      </CardContent>
    </Card>
  )
}

export default TrendCard
