// Overall Performance — the cross-section roll-up. The health score is the mean
// of whichever components actually have data, so the backend returns null (not
// zero) when there is nothing to score; this renders that distinction honestly.
import { Activity, Gauge, Target, Send, MessageSquareReply } from "lucide-react"
import { Card, CardContent } from "@/components/ui/Card"
import { Progress } from "@/components/ui/Progress"
import SectionHeading from "@/components/analytics/SectionHeading"
import EmptyState from "@/components/common/EmptyState"
import { cn } from "@/lib/utils"

const COMPONENT_META = {
  ats: { label: "ATS Score", icon: Gauge },
  match: { label: "Avg JD Match", icon: Target },
  response: { label: "Response Rate", icon: MessageSquareReply },
  email: { label: "Email Success", icon: Send },
}

const RATE_LABELS = [
  ["response_rate", "Response"],
  ["interview_rate", "Interview"],
  ["offer_rate", "Offer"],
  ["selection_rate", "Selection"],
  ["email_success_rate", "Email Success"],
]

function healthTone(score) {
  if (score === null || score === undefined) return "text-muted-foreground"
  if (score >= 80) return "text-success"
  if (score >= 60) return "text-warning"
  return "text-error"
}

export const PerformanceSection = ({ performance }) => {
  const p = performance || {}
  const health = p.health_score

  return (
    <section className="space-y-4">
      <SectionHeading
        icon={Activity}
        title="Overall Performance"
        description="A single health score averaged across every metric you have data for."
      />

      {!p.has_data ? (
        <EmptyState
          title="Nothing to score yet"
          description="Once you have ATS scores, matches, applications or campaigns, your health score appears here."
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Health score */}
          <Card className="border border-border/80">
            <CardContent className="flex h-full flex-col justify-center gap-3 p-5">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                Health Score
              </span>
              <div className="flex items-baseline gap-1">
                <span className={cn("text-4xl font-bold tabular-nums", healthTone(health))}>
                  {health ?? "—"}
                </span>
                {health !== null && health !== undefined && (
                  <span className="text-sm font-semibold text-muted-foreground/70">/ 100</span>
                )}
              </div>
              <Progress value={health ?? 0} className="h-2" />
              <p className="text-[10px] leading-relaxed text-muted-foreground/75">
                Averaged from {p.components?.length ?? 0} metric
                {(p.components?.length ?? 0) === 1 ? "" : "s"} with data.
              </p>
            </CardContent>
          </Card>

          {/* Components */}
          <Card className="border border-border/80 lg:col-span-2">
            <CardContent className="grid grid-cols-1 gap-4 p-5 sm:grid-cols-2">
              <div className="space-y-3">
                <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                  Score Components
                </span>
                {(p.components || []).map((c) => {
                  const meta = COMPONENT_META[c.key] || { label: c.key, icon: Activity }
                  const Icon = meta.icon
                  return (
                    <div key={c.key} className="space-y-1">
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="flex items-center gap-1.5 text-muted-foreground/85">
                          <Icon className="h-3 w-3" />
                          {meta.label}
                        </span>
                        <span className="font-semibold tabular-nums text-foreground">{c.value}%</span>
                      </div>
                      <Progress value={c.value} className="h-1.5" />
                    </div>
                  )
                })}
              </div>

              <div className="space-y-3">
                <span className="block text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                  Key Rates
                </span>
                <div className="space-y-2">
                  {RATE_LABELS.map(([key, label]) => (
                    <div key={key} className="flex items-center justify-between text-[11px]">
                      <span className="text-muted-foreground/85">{label}</span>
                      <span className="font-semibold tabular-nums text-foreground">
                        {p.rates?.[key] ?? 0}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </section>
  )
}

export default PerformanceSection
