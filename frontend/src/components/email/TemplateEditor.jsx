// Template editor: subject, body, signature with character counts, variable
// chips, save/reset and an unsaved-changes warning.
import { useMemo, useState } from "react"
import { Save, RotateCcw, Loader2, AlertCircle } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card"
import { Input } from "@/components/ui/Input"
import { Textarea } from "@/components/ui/Textarea"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"
import { emailService } from "@/services/emailService"
import { EMAIL_VARIABLES } from "@/constants/api"

function Counter({ value }) {
  return <span className="text-[11px] text-muted-foreground/60">{(value || "").length} chars</span>
}

export const TemplateEditor = ({ template, onChange, onSaved }) => {
  const initial = useMemo(
    () => ({ subject: template?.subject || "", body: template?.body || "", signature: template?.signature || "" }),
    [template]
  )
  const [form, setForm] = useState(initial)
  const [saving, setSaving] = useState(false)

  // Re-sync when the loaded template changes (adjust state during render).
  const [prev, setPrev] = useState(template)
  if (template !== prev) {
    setPrev(template)
    setForm(initial)
  }

  const dirty =
    form.subject !== initial.subject || form.body !== initial.body || form.signature !== initial.signature

  const update = (key) => (e) => {
    const next = { ...form, [key]: e.target.value }
    setForm(next)
    onChange?.(next)
  }

  const insertVar = (field, variable) => {
    const next = { ...form, [field]: `${form[field]}{{${variable}}}` }
    setForm(next)
    onChange?.(next)
  }

  const save = async () => {
    if (!form.subject.trim()) { toast.error("Subject is required."); return }
    if (!form.body.trim()) { toast.error("Body is required."); return }
    setSaving(true)
    try {
      const saved = await emailService.saveTemplate(form)
      toast.success("Template saved.")
      onSaved?.(saved)
    } catch (err) {
      toast.error(err.message || "Failed to save template.")
    } finally {
      setSaving(false)
    }
  }

  const reset = () => { setForm(initial); onChange?.(initial) }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center justify-between text-sm">
          <span>Email Template</span>
          {dirty && (
            <span className="flex items-center gap-1 text-[11px] font-normal text-warning">
              <AlertCircle className="h-3 w-3" /> Unsaved changes
            </span>
          )}
        </CardTitle>
        <CardDescription>One reusable template. Use variables to personalise each email.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap gap-1.5">
          <span className="text-[11px] text-muted-foreground/70">Insert into body:</span>
          {EMAIL_VARIABLES.map((v) => (
            <button key={v} type="button" onClick={() => insertVar("body", v)}
              className="rounded-md border border-border/60 bg-secondary/40 px-2 py-0.5 text-[11px] font-mono text-primary hover:bg-secondary cursor-pointer">
              {`{{${v}}}`}
            </button>
          ))}
        </div>

        <div>
          <div className="mb-1 flex items-center justify-between">
            <label className="text-xs font-semibold text-muted-foreground/80">Subject</label>
            <Counter value={form.subject} />
          </div>
          <Input value={form.subject} onChange={update("subject")} placeholder="e.g. Opportunity for {{name}}" />
        </div>

        <div>
          <div className="mb-1 flex items-center justify-between">
            <label className="text-xs font-semibold text-muted-foreground/80">Body</label>
            <Counter value={form.body} />
          </div>
          <Textarea value={form.body} onChange={update("body")} placeholder="Hi {{name}}, I noticed {{company}} is hiring…" className="h-40" />
        </div>

        <div>
          <div className="mb-1 flex items-center justify-between">
            <label className="text-xs font-semibold text-muted-foreground/80">Signature</label>
            <Counter value={form.signature} />
          </div>
          <Textarea value={form.signature} onChange={update("signature")} placeholder="Best regards,&#10;Your Name" className="h-20" />
        </div>

        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={reset} disabled={!dirty || saving} className="cursor-pointer">
            <RotateCcw className="h-3.5 w-3.5" /> Reset
          </Button>
          <Button onClick={save} disabled={!dirty || saving} className="cursor-pointer">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Save
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

export default TemplateEditor
