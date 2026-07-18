// A single ATS compatibility check. Passing / info checks render as a compact
// row; warning and failed checks expand to show the Issue / Reason / Fix
// recommendation required by Stage 6.
import { statusMeta } from "./atsStatus"
import { cn } from "@/lib/utils"

export const ATSCheckItem = ({ check }) => {
  const meta = statusMeta(check.status)
  const Icon = meta.icon
  const hasRecommendation = check.status === "warning" || check.status === "failed"

  return (
    <div
      className={cn(
        "flex gap-3 rounded-lg border p-3 transition-colors",
        hasRecommendation ? `${meta.bg} ${meta.border}` : "border-border/40 bg-card/40"
      )}
    >
      <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", meta.text)} />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-baseline justify-between gap-x-2">
          <p className="text-sm font-semibold text-foreground">{check.title}</p>
          <span className={cn("text-[11px] font-medium uppercase tracking-wide", meta.text)}>
            {meta.label}
          </span>
        </div>
        <p className="mt-0.5 text-xs text-muted-foreground/90 break-words">{check.detail}</p>

        {hasRecommendation && (check.issue || check.reason || check.fix) && (
          <dl className="mt-2.5 space-y-1.5 border-t border-border/40 pt-2.5">
            {check.issue && (
              <Recommendation label="Issue" value={check.issue} />
            )}
            {check.reason && (
              <Recommendation label="Reason" value={check.reason} />
            )}
            {check.fix && (
              <Recommendation label="Fix" value={check.fix} accent={meta.text} />
            )}
          </dl>
        )}
      </div>
    </div>
  )
}

const Recommendation = ({ label, value, accent }) => (
  <div className="flex gap-2 text-xs">
    <dt className={cn("w-12 shrink-0 font-semibold", accent || "text-muted-foreground/70")}>
      {label}
    </dt>
    <dd className="flex-1 text-muted-foreground/90 break-words">{value}</dd>
  </div>
)

export default ATSCheckItem
