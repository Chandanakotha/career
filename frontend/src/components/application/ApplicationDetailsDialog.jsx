// Application details dialog: company, title, applied date, status, original match
// score + recommendation, editable job link and notes, plus a link to the JD
// analysis.
import { useState } from "react"
import { Building2, CalendarDays, LinkIcon, FileSearch, Save, Loader2 } from "lucide-react"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/Dialog"
import { Input } from "@/components/ui/Input"
import { Button } from "@/components/ui/Button"
import { formatDate } from "@/lib/helpers"
import StatusDropdown from "./StatusDropdown"
import StatusBadge from "./StatusBadge"
import NotesEditor from "./NotesEditor"
import MatchScoreBadge from "@/components/jd/MatchScoreBadge"

function Row({ icon: Icon, label, children }) {
  return (
    <div className="flex items-start gap-2 text-xs">
      <Icon className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground/70" />
      <div className="flex-1">
        <span className="text-muted-foreground/70">{label}: </span>
        <span className="text-foreground">{children}</span>
      </div>
    </div>
  )
}

export const ApplicationDetailsDialog = ({ open, application, onOpenChange, onUpdate, onStatusChange, onAnalyze }) => {
  const [jobLink, setJobLink] = useState(application?.job_link || "")
  const [savingLink, setSavingLink] = useState(false)

  // Re-sync when a different application is opened (adjust state during render).
  const [prevApp, setPrevApp] = useState(application)
  if (application !== prevApp) {
    setPrevApp(application)
    setJobLink(application?.job_link || "")
  }

  if (!application) return null

  const saveLink = async () => {
    setSavingLink(true)
    try {
      await onUpdate(application.id, { job_link: jobLink })
    } finally {
      setSavingLink(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{application.job_title || "Untitled Role"}</DialogTitle>
          <DialogDescription>{application.company_name || "Unknown company"}</DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="grid gap-2">
            <Row icon={Building2} label="Company">{application.company_name || "—"}</Row>
            <Row icon={CalendarDays} label="Applied">{formatDate(application.applied_date)}</Row>
            <Row icon={FileSearch} label="Original match">
              {application.match_score != null
                ? <span className="inline-flex items-center gap-2"><MatchScoreBadge match={{ match_score: application.match_score }} size="md" /> {application.recommendation || ""}</span>
                : "Not available"}
            </Row>
          </div>

          <div>
            <p className="mb-1.5 text-xs font-semibold text-muted-foreground/80">Status</p>
            <div className="flex items-center gap-2">
              <StatusDropdown value={application.status} onChange={(s) => onStatusChange(application.id, s)} />
              <StatusBadge status={application.status} />
            </div>
          </div>

          <div>
            <p className="mb-1.5 text-xs font-semibold text-muted-foreground/80">Job Link</p>
            <div className="flex items-center gap-2">
              <div className="relative flex-1">
                <LinkIcon className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground/60" />
                <Input value={jobLink} onChange={(e) => setJobLink(e.target.value)} placeholder="https://…" className="pl-8" />
              </div>
              <Button size="sm" variant="outline" onClick={saveLink} disabled={savingLink || jobLink === (application.job_link || "")} className="cursor-pointer">
                {savingLink ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
              </Button>
            </div>
          </div>

          <NotesEditor value={application.notes} onSave={(notes) => onUpdate(application.id, { notes })} />

          {application.jd_id && (
            <Button variant="outline" onClick={() => onAnalyze(application.jd_id)} className="w-full cursor-pointer">
              <FileSearch className="h-4 w-4" /> Open Job Analysis
            </Button>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default ApplicationDetailsDialog
