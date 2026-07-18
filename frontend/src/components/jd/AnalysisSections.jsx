// Section cards for the JD Analysis page (Stage 9). Each renders one evidence-
// based section; all data comes from the backend analysis — nothing is inferred
// on the client.
import { useState } from "react"
import {
  HelpCircle, CheckCircle2, XCircle, AlertTriangle, BookOpen, Lightbulb,
  Tags, ClipboardList, ChevronDown, ThumbsUp, MinusCircle, PlusCircle,
} from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { cn } from "@/lib/utils"

// ---- shared building blocks ------------------------------------------------

function SectionCard({ icon: Icon, title, count, accent, children, tint }) {
  return (
    <Card className={tint}>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Icon className={cn("h-4 w-4", accent || "text-primary")} />
          {title}
          {count != null && <span className="text-xs font-normal text-muted-foreground/60">{count}</span>}
        </CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  )
}

function Tag({ label, tone }) {
  const cls = {
    success: "bg-success/10 text-success border-success/20",
    error: "bg-error/10 text-error border-error/20",
    warning: "bg-warning/10 text-warning border-warning/20",
    muted: "bg-secondary text-muted-foreground border-border/50",
  }[tone || "muted"]
  return <span className={cn("rounded-md border px-2 py-0.5 text-xs font-medium", cls)}>{label}</span>
}

function EmptyLine({ children }) {
  return <p className="text-xs text-muted-foreground/60">{children}</p>
}

// ---- Section 1: Why this score --------------------------------------------

export function WhyScoreCard({ bullets }) {
  return (
    <SectionCard icon={HelpCircle} title="Why This Score?">
      <ul className="space-y-2">
        {bullets.map((b, i) => (
          <li key={i} className="flex gap-2 text-xs text-muted-foreground/90">
            <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-primary" />
            <span>{b}</span>
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}

// ---- Section 2: Matching strengths ----------------------------------------

export function StrengthCard({ strengths }) {
  return (
    <SectionCard icon={CheckCircle2} title="Matching Strengths" count={strengths.length} accent="text-success">
      {strengths.length === 0 ? (
        <EmptyLine>No overlapping skills were found between your resume and this JD.</EmptyLine>
      ) : (
        <div className="flex flex-wrap gap-1.5">
          {strengths.map((s) => <Tag key={s} label={s} tone="success" />)}
        </div>
      )}
    </SectionCard>
  )
}

// ---- Section 3: Missing requirements (critical / optional) ----------------

export function MissingRequirementsCard({ missing }) {
  const critical = missing?.critical || []
  const optional = missing?.optional || []
  return (
    <SectionCard icon={XCircle} title="Missing Requirements" accent="text-error">
      <div className="space-y-3">
        <div>
          <p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-error">
            <AlertTriangle className="h-3 w-3" /> Critical
          </p>
          {critical.length === 0 ? (
            <EmptyLine>None — your resume covers the critical requirements.</EmptyLine>
          ) : (
            <div className="flex flex-wrap gap-1.5">{critical.map((m) => <Tag key={m} label={m} tone="error" />)}</div>
          )}
        </div>
        <div>
          <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-warning">Optional</p>
          {optional.length === 0 ? (
            <EmptyLine>None.</EmptyLine>
          ) : (
            <div className="flex flex-wrap gap-1.5">{optional.map((m) => <Tag key={m} label={m} tone="warning" />)}</div>
          )}
        </div>
      </div>
    </SectionCard>
  )
}

// ---- Section 4: Preparation guide -----------------------------------------

export function PreparationCard({ items }) {
  return (
    <SectionCard icon={BookOpen} title="Preparation Guide" count={items.length}>
      {items.length === 0 ? (
        <EmptyLine>No specific preparation needed — you match the key requirements.</EmptyLine>
      ) : (
        <ul className="space-y-1.5">
          {items.map((it, i) => (
            <li key={i} className="flex gap-2 text-xs text-muted-foreground/90">
              <BookOpen className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />{it}
            </li>
          ))}
        </ul>
      )}
    </SectionCard>
  )
}

// ---- Section 5: Suggested resume improvements -----------------------------

export function ResumeImprovementCard({ items }) {
  return (
    <SectionCard icon={Lightbulb} title="Suggested Resume Improvements" count={items.length} accent="text-warning">
      <ul className="space-y-1.5">
        {items.map((it, i) => (
          <li key={i} className="flex gap-2 text-xs text-muted-foreground/90">
            <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warning" />{it}
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}

// ---- Section 6: Missing keywords ------------------------------------------

export function KeywordComparisonCard({ keywords }) {
  const matched = keywords?.matched || []
  const missing = keywords?.missing || []
  return (
    <SectionCard icon={Tags} title="Keyword Comparison">
      <div className="space-y-3">
        <div>
          <p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-success">
            <PlusCircle className="h-3 w-3" /> Present in resume ({matched.length})
          </p>
          {matched.length === 0 ? <EmptyLine>None.</EmptyLine> : (
            <div className="flex flex-wrap gap-1.5">{matched.map((k) => <Tag key={k} label={k} tone="success" />)}</div>
          )}
        </div>
        <div>
          <p className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-error">
            <MinusCircle className="h-3 w-3" /> Missing from resume ({missing.length})
          </p>
          {missing.length === 0 ? <EmptyLine>None — all key JD keywords appear in your resume.</EmptyLine> : (
            <div className="flex flex-wrap gap-1.5">{missing.map((k) => <Tag key={k} label={k} tone="error" />)}</div>
          )}
        </div>
      </div>
    </SectionCard>
  )
}

// ---- Section 7: JD summary (expandable) -----------------------------------

export function JDSummaryCard({ summary }) {
  const [open, setOpen] = useState(true)
  return (
    <Card>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between p-6 pb-3 text-left cursor-pointer"
      >
        <span className="flex items-center gap-2 text-sm font-bold text-foreground">
          <ClipboardList className="h-4 w-4 text-primary" /> Job Description Summary
        </span>
        <ChevronDown className={cn("h-4 w-4 text-muted-foreground transition-transform", open && "rotate-180")} />
      </button>
      {open && (
        <CardContent className="space-y-3 pt-0">
          <SummaryRow label="Primary role" value={summary.role} />
          {summary.responsibilities?.length > 0 && (
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground/60">Key responsibilities</p>
              <ul className="list-disc space-y-0.5 pl-4 text-xs text-muted-foreground/90">
                {summary.responsibilities.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            </div>
          )}
          <TagRow label="Required technologies" tags={summary.required_technologies} tone="success" />
          <TagRow label="Preferred qualifications" tags={summary.preferred_qualifications} tone="warning" />
        </CardContent>
      )}
    </Card>
  )
}

function SummaryRow({ label, value }) {
  return (
    <div>
      <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground/60">{label}</p>
      <p className="text-xs text-foreground">{value || "—"}</p>
    </div>
  )
}

function TagRow({ label, tags, tone }) {
  if (!tags?.length) return null
  return (
    <div>
      <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground/60">{label}</p>
      <div className="flex flex-wrap gap-1.5">{tags.map((t) => <Tag key={t} label={t} tone={tone} />)}</div>
    </div>
  )
}

// ---- Section 8: Decision box ----------------------------------------------

export function DecisionSummaryCard({ decision }) {
  const tone = { high: "success", medium: "warning", low: "error" }[decision.level] || "muted"
  const Icon = { high: ThumbsUp, medium: AlertTriangle, low: XCircle }[decision.level] || HelpCircle
  const border = { success: "border-success/30 bg-success/5", warning: "border-warning/30 bg-warning/5", error: "border-error/30 bg-error/5", muted: "" }[tone]
  const accent = { success: "text-success", warning: "text-warning", error: "text-error", muted: "text-primary" }[tone]
  return (
    <Card className={border}>
      <CardHeader className="pb-3">
        <CardTitle className={cn("flex items-center gap-2 text-sm", accent)}>
          <Icon className="h-4 w-4" /> {decision.headline}
        </CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-xs leading-relaxed text-muted-foreground/90">{decision.message}</p>
      </CardContent>
    </Card>
  )
}

// ---- Progress indicators: factor breakdown --------------------------------

export function FactorBreakdownCard({ breakdown }) {
  if (!breakdown?.length) return null
  return (
    <SectionCard icon={ClipboardList} title="Score Breakdown">
      <div className="space-y-2.5">
        {breakdown.map((b) => (
          <div key={b.factor}>
            <div className="flex items-baseline justify-between text-xs">
              <span className="font-medium text-foreground">{b.label}</span>
              <span className="text-muted-foreground/70">
                {b.determined ? `${b.percentage}%` : "Not determined"}
              </span>
            </div>
            <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-secondary">
              <div
                className={cn("h-full rounded-full", b.determined ? "bg-primary" : "bg-muted-foreground/30")}
                style={{ width: b.determined ? `${b.percentage}%` : "100%", transition: "width 500ms ease" }}
              />
            </div>
          </div>
        ))}
      </div>
    </SectionCard>
  )
}
