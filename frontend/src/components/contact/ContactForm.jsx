// Reusable contact form used by both the Add dialog and the Details panel.
import { useState } from "react"
import { Loader2 } from "lucide-react"
import { Input } from "@/components/ui/Input"
import { Textarea } from "@/components/ui/Textarea"
import { Button } from "@/components/ui/Button"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { CONTACT_STATUSES } from "@/constants/api"

function Field({ label, children }) {
  return (
    <div>
      <label className="mb-1 block text-xs font-semibold text-muted-foreground/80">{label}</label>
      {children}
    </div>
  )
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export const ContactForm = ({ initial = {}, onSubmit, submitLabel = "Save" }) => {
  const [form, setForm] = useState({
    name: initial.name || "", email: initial.email || "", company: initial.company || "",
    job_title: initial.job_title || "", phone: initial.phone || "", linkedin: initial.linkedin || "",
    status: initial.status || "Not Mailed", notes: initial.notes || "",
  })
  const [saving, setSaving] = useState(false)

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await onSubmit(form)
    } finally {
      setSaving(false)
    }
  }

  const valid = form.name.trim() && EMAIL_RE.test(form.email.trim())

  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Name *"><Input value={form.name} onChange={set("name")} placeholder="Jane Recruiter" /></Field>
        <Field label="Email *"><Input value={form.email} onChange={set("email")} placeholder="jane@company.com" /></Field>
        <Field label="Job Title"><Input value={form.job_title} onChange={set("job_title")} placeholder="Recruiter" /></Field>
        <Field label="Company"><Input value={form.company} onChange={set("company")} placeholder="Acme Corp" /></Field>
        <Field label="Phone"><Input value={form.phone} onChange={set("phone")} placeholder="Optional" /></Field>
        <Field label="LinkedIn"><Input value={form.linkedin} onChange={set("linkedin")} placeholder="Optional" /></Field>
      </div>
      <Field label="Status">
        <Select value={form.status} onValueChange={(v) => setForm((f) => ({ ...f, status: v }))}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>
            {CONTACT_STATUSES.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}
          </SelectContent>
        </Select>
      </Field>
      <Field label="Notes">
        <Textarea value={form.notes} onChange={set("notes")} placeholder="Optional notes…" className="h-20" />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" disabled={!valid || saving} className="cursor-pointer">
          {saving && <Loader2 className="h-4 w-4 animate-spin" />} {submitLabel}
        </Button>
      </div>
    </form>
  )
}

export default ContactForm
