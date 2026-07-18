// Resume + Application preferences. Two cards, one save path — each control
// writes the single field it owns, so a slow save can't clobber a neighbour.
import { useState } from "react"
import { FileText, Briefcase, Loader2 } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import { Switch } from "@/components/ui/Switch"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"
import { RESUME_SORT_ORDERS } from "@/constants/api"

const SORT_LABELS = {
  newest: "Newest first",
  oldest: "Oldest first",
  company_az: "Company A–Z",
  company_za: "Company Z–A",
  title_az: "Job title A–Z",
  score_desc: "Highest match",
  score_asc: "Lowest match",
}

function Row({ label, hint, children }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div className="min-w-0 space-y-0.5">
        <p className="text-xs font-bold text-foreground">{label}</p>
        {hint && <p className="text-[10px] leading-relaxed text-muted-foreground/75">{hint}</p>}
      </div>
      <div className="shrink-0">{children}</div>
    </div>
  )
}

export const PreferencesSection = ({ preferences = {}, onChanged }) => {
  const [busy, setBusy] = useState(null)
  const resume = preferences.resume || {}
  const application = preferences.application || {}

  // One field at a time: the backend only touches what it's sent.
  const save = async (field, value, label) => {
    setBusy(field)
    try {
      const { preferences: updated } = await settingsService.updatePreferences({ [field]: value })
      onChanged?.(updated)
      toast.success(`${label} saved.`)
    } catch (err) {
      toast.error(err?.message || `Couldn't save ${label.toLowerCase()}.`)
    } finally {
      setBusy(null)
    }
  }

  const spinner = (field) =>
    busy === field ? <Loader2 className="h-3.5 w-3.5 animate-spin text-muted-foreground" /> : null

  return (
    <>
      <SettingsCard
        id="resume-preferences"
        icon={FileText}
        title="Resume Preferences"
        description="Defaults for your resume library."
      >
        <Row label="Default active resume" hint="Used for ATS checks and JD matching.">
          <div className="flex items-center gap-2">
            {spinner("active_resume_id")}
            <Select
              value={resume.active_resume_id ? String(resume.active_resume_id) : undefined}
              onValueChange={(v) => save("active_resume_id", Number(v), "Active resume")}
              disabled={!resume.available?.length}
            >
              <SelectTrigger className="h-9 w-[190px] text-xs">
                <SelectValue placeholder={resume.available?.length ? "Choose…" : "No resumes yet"} />
              </SelectTrigger>
              <SelectContent>
                {(resume.available || []).map((r) => (
                  <SelectItem key={r.id} value={String(r.id)}>{r.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </Row>

        <Row
          label="Auto-run ATS after upload"
          hint="Score a resume as soon as it's uploaded, instead of waiting for you to ask."
        >
          <div className="flex items-center gap-2">
            {spinner("auto_run_ats")}
            <Switch
              checked={Boolean(resume.auto_run_ats)}
              onCheckedChange={(v) => save("auto_run_ats", v, "Auto-run ATS")}
              className="cursor-pointer"
            />
          </div>
        </Row>

        <Row label="Default display order" hint="How your resume list is sorted.">
          <div className="flex items-center gap-2">
            {spinner("resume_sort_order")}
            <Select
              value={resume.sort_order}
              onValueChange={(v) => save("resume_sort_order", v, "Display order")}
            >
              <SelectTrigger className="h-9 w-[190px] text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {RESUME_SORT_ORDERS.map((o) => (
                  <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </Row>
      </SettingsCard>

      <SettingsCard
        id="application-preferences"
        icon={Briefcase}
        title="Application Preferences"
        description="Defaults for the application tracker."
      >
        <Row label="Default status" hint="The status a newly tracked application starts in.">
          <div className="flex items-center gap-2">
            {spinner("default_application_status")}
            <Select
              value={application.default_status}
              onValueChange={(v) => save("default_application_status", v, "Default status")}
            >
              <SelectTrigger className="h-9 w-[190px] text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {(application.status_options || []).map((s) => (
                  <SelectItem key={s} value={s}>{s}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </Row>

        <Row label="Default sort order" hint="How the application list is sorted when you open it.">
          <div className="flex items-center gap-2">
            {spinner("default_application_sort")}
            <Select
              value={application.default_sort}
              onValueChange={(v) => save("default_application_sort", v, "Default sort")}
            >
              <SelectTrigger className="h-9 w-[190px] text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {(application.sort_options || []).map((s) => (
                  <SelectItem key={s} value={s}>{SORT_LABELS[s] || s}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </Row>

        <Row label="Default filter" hint="The status filter applied when you open the tracker.">
          <div className="flex items-center gap-2">
            {spinner("default_application_filter")}
            <Select
              value={application.default_filter}
              onValueChange={(v) => save("default_application_filter", v, "Default filter")}
            >
              <SelectTrigger className="h-9 w-[190px] text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {(application.filter_options || []).map((s) => (
                  <SelectItem key={s} value={s}>{s}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </Row>
      </SettingsCard>
    </>
  )
}

export default PreferencesSection
