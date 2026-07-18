// Sortable JD results table. Columns: Company, Job Title, Match Score,
// Recommendation, Upload Date, Actions. Clicking a row opens the detailed
// analysis page (Stage 9).
import { Trash2, FileText, ClipboardPaste, ChevronRight } from "lucide-react"
import {
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "@/components/ui/Table"
import { formatDate } from "@/lib/helpers"
import MatchScoreBadge from "./MatchScoreBadge"
import RecommendationBadge from "./RecommendationBadge"

function SourceIcon({ source }) {
  const Icon = source === "paste" ? ClipboardPaste : FileText
  return <Icon className="h-3.5 w-3.5 text-muted-foreground/70" />
}

export const JDTable = ({ jobs, onView, onDelete }) => {
  return (
    <div className="rounded-lg border border-border bg-card overflow-hidden">
      <div className="w-full overflow-x-auto">
        <Table className="min-w-[760px]">
          <TableHeader>
            <TableRow>
              <TableHead>Company</TableHead>
              <TableHead>Job Title</TableHead>
              <TableHead>Match</TableHead>
              <TableHead>Recommendation</TableHead>
              <TableHead>Uploaded</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {jobs.map((job) => (
              <TableRow key={job.id} className="cursor-pointer" onClick={() => onView?.(job)}>
                <TableCell>
                  <div className="flex items-center gap-2">
                    <SourceIcon source={job.source} />
                    <span className="max-w-[180px] truncate font-medium text-foreground" title={job.company_name}>
                      {job.company_name}
                    </span>
                  </div>
                </TableCell>
                <TableCell>
                  <span className="max-w-[200px] truncate text-foreground/90" title={job.job_title}>
                    {job.job_title}
                  </span>
                </TableCell>
                <TableCell><MatchScoreBadge match={job.match} /></TableCell>
                <TableCell><RecommendationBadge match={job.match} /></TableCell>
                <TableCell className="text-muted-foreground whitespace-nowrap">
                  {formatDate(job.created_at)}
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex items-center justify-end gap-1">
                    <button
                      type="button"
                      onClick={(e) => { e.stopPropagation(); onView?.(job) }}
                      className="inline-flex h-8 items-center gap-1 rounded-md px-2 text-xs font-medium text-primary hover:bg-primary/10 transition-colors cursor-pointer"
                      title="View analysis"
                    >
                      Analyze <ChevronRight className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={(e) => { e.stopPropagation(); onDelete?.(job) }}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground hover:bg-error/10 hover:text-error transition-colors cursor-pointer"
                      title="Delete job description"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}

export default JDTable
