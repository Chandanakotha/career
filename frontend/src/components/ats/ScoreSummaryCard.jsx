// The hero summary: circular score, status badge, interpretation and a compact
// Passed / Warnings / Critical count row.
import { Card, CardContent } from "@/components/ui/Card"
import CircularScore from "./CircularScore"
import { reportColor } from "@/utils/scoreCalculator"

function CountPill({ label, value, className }) {
  return (
    <div className="flex flex-col items-center rounded-lg border border-border/50 bg-card/50 px-3 py-2">
      <span className={`text-lg font-bold leading-none ${className}`}>{value}</span>
      <span className="mt-1 text-[11px] font-medium text-muted-foreground/70">{label}</span>
    </div>
  )
}

export const ScoreSummaryCard = ({ report }) => {
  const { hex, soft } = reportColor(report)
  const summary = report.summary || {}

  return (
    <Card>
      <CardContent className="flex flex-col items-center gap-6 p-6 sm:flex-row sm:items-center sm:gap-8">
        <CircularScore report={report} />

        <div className="flex-1 text-center sm:text-left">
          <div className="mb-2 flex flex-wrap items-center justify-center gap-2 sm:justify-start">
            <span
              className="inline-flex items-center rounded-full px-3 py-1 text-xs font-bold"
              style={{ color: hex, backgroundColor: soft }}
            >
              {report.grade}
            </span>
            <span className="text-xs text-muted-foreground/70">ATS Compatibility</span>
          </div>
          <h2 className="text-lg font-bold text-foreground">{report.interpretation}</h2>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground/80">
            This score reflects how well your resume parses through Applicant Tracking Systems —
            not the quality of your skills or experience.
          </p>

          <div className="mt-4 grid grid-cols-4 gap-2">
            <CountPill label="Passed" value={summary.passed ?? 0} className="text-success" />
            <CountPill label="Warnings" value={summary.warning ?? 0} className="text-warning" />
            <CountPill label="Critical" value={summary.failed ?? 0} className="text-error" />
            <CountPill label="Info" value={summary.information ?? 0} className="text-muted-foreground" />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export default ScoreSummaryCard
