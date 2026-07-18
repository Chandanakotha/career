// Application tracker table. Columns: Company, Job Title, Applied Date, Status,
// Match, Job Link, Actions. Status is editable inline; actions cover analysis,
// details/notes, open/copy link and delete.
import { ExternalLink, Copy, Trash2, FileSearch, Pencil } from "lucide-react"
import {
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "@/components/ui/Table"
import { formatDate } from "@/lib/helpers"
import StatusDropdown from "./StatusDropdown"
import MatchScoreBadge from "@/components/jd/MatchScoreBadge"

function IconButton({ title, onClick, children, danger }) {
  return (
    <button
      type="button"
      title={title}
      onClick={onClick}
      className={`inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground transition-colors cursor-pointer ${
        danger ? "hover:bg-error/10 hover:text-error" : "hover:bg-muted hover:text-foreground"
      }`}
    >
      {children}
    </button>
  )
}

export const ApplicationTable = ({
  applications, onStatusChange, onView, onAnalyze, onCopyLink, onDelete,
}) => {
  return (
    <div className="rounded-lg border border-border bg-card overflow-hidden">
      <div className="w-full overflow-x-auto">
        <Table className="min-w-[900px]">
          <TableHeader>
            <TableRow>
              <TableHead>Company</TableHead>
              <TableHead>Job Title</TableHead>
              <TableHead>Applied</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Match</TableHead>
              <TableHead>Link</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {applications.map((a) => (
              <TableRow key={a.id}>
                <TableCell>
                  <span className="max-w-[160px] truncate font-medium text-foreground block" title={a.company_name}>
                    {a.company_name || "—"}
                  </span>
                </TableCell>
                <TableCell>
                  <span className="max-w-[180px] truncate text-foreground/90 block" title={a.job_title}>
                    {a.job_title || "—"}
                  </span>
                </TableCell>
                <TableCell className="text-muted-foreground whitespace-nowrap">{formatDate(a.applied_date)}</TableCell>
                <TableCell>
                  <StatusDropdown value={a.status} onChange={(s) => onStatusChange(a.id, s)} className="h-8 w-[180px]" />
                </TableCell>
                <TableCell><MatchScoreBadge match={a.match_score != null ? { match_score: a.match_score } : null} /></TableCell>
                <TableCell>
                  {a.job_link ? (
                    <div className="flex items-center gap-1">
                      <IconButton title="Open job link" onClick={() => window.open(a.job_link, "_blank", "noopener")}>
                        <ExternalLink className="h-4 w-4" />
                      </IconButton>
                      <IconButton title="Copy job link" onClick={() => onCopyLink(a.job_link)}>
                        <Copy className="h-4 w-4" />
                      </IconButton>
                    </div>
                  ) : (
                    <span className="text-xs text-muted-foreground/50">—</span>
                  )}
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex items-center justify-end gap-1">
                    {a.jd_id && (
                      <IconButton title="Open job analysis" onClick={() => onAnalyze(a.jd_id)}>
                        <FileSearch className="h-4 w-4" />
                      </IconButton>
                    )}
                    <IconButton title="Details & notes" onClick={() => onView(a)}>
                      <Pencil className="h-4 w-4" />
                    </IconButton>
                    <IconButton title="Delete application" onClick={() => onDelete(a)} danger>
                      <Trash2 className="h-4 w-4" />
                    </IconButton>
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

export default ApplicationTable
