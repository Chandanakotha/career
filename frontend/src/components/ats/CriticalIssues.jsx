// Critical issues that significantly break ATS parsing (image-only, encrypted,
// unreadable text, missing contact info, unsupported format). Highlighted in red.
import { XCircle } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"

function IssueCard({ issue }) {
  return (
    <div className="rounded-lg border border-error/30 bg-error/10 p-3">
      <div className="flex items-start gap-2.5">
        <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-error" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-foreground">{issue.title}</p>
          {issue.issue && <p className="mt-0.5 text-xs text-muted-foreground/90">{issue.issue}</p>}
          {issue.fix && (
            <p className="mt-1.5 text-xs">
              <span className="font-semibold text-error">Fix: </span>
              <span className="text-muted-foreground/90">{issue.fix}</span>
            </p>
          )}
        </div>
      </div>
    </div>
  )
}

export const CriticalIssues = ({ issues = [] }) => {
  if (!issues.length) return null
  return (
    <Card className="border-error/20">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm text-error">
          <XCircle className="h-4 w-4" /> Critical Issues
          <span className="text-xs font-normal text-muted-foreground/60">{issues.length}</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2.5">
        {issues.map((issue) => (
          <IssueCard key={issue.id} issue={issue} />
        ))}
      </CardContent>
    </Card>
  )
}

export default CriticalIssues
