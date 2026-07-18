// JD Upload Card — add a job description by pasting text or uploading a
// TXT / PDF / DOCX file. Company and title are optional (inferred when omitted).
import { useState } from "react"
import { ClipboardPaste, Upload, Loader2, FileText } from "lucide-react"
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/Tabs"
import { Input } from "@/components/ui/Input"
import { Textarea } from "@/components/ui/Textarea"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"
import { jobService } from "@/services/jobService"
import { JD_ACCEPT_ATTR, JD_ALLOWED_EXTENSIONS } from "@/constants/api"

function Field({ label, children }) {
  return (
    <div>
      <label className="mb-1.5 block text-xs font-semibold text-muted-foreground/80">{label}</label>
      {children}
    </div>
  )
}

export const JDUploadCard = ({ onUploaded }) => {
  const [tab, setTab] = useState("paste")
  const [company, setCompany] = useState("")
  const [title, setTitle] = useState("")
  const [text, setText] = useState("")
  const [file, setFile] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const reset = () => {
    setCompany(""); setTitle(""); setText(""); setFile(null)
  }

  const submit = async () => {
    if (tab === "paste" && text.trim().length < 20) {
      toast.error("Please paste a longer job description.")
      return
    }
    if (tab === "file") {
      if (!file) { toast.error("Please choose a file to upload."); return }
      const ext = file.name.split(".").pop()?.toLowerCase()
      if (!JD_ALLOWED_EXTENSIONS.includes(ext)) {
        toast.error("Unsupported file type. Upload a TXT, PDF or DOCX file.")
        return
      }
    }
    setSubmitting(true)
    try {
      const jd = await jobService.upload({
        jdText: tab === "paste" ? text : undefined,
        file: tab === "file" ? file : undefined,
        companyName: company || undefined,
        jobTitle: title || undefined,
      })
      toast.success("Job description added.")
      reset()
      onUploaded?.(jd)
    } catch (err) {
      toast.error(err.message || "Failed to add the job description.")
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-4">
      <Tabs value={tab} onValueChange={setTab}>
        <TabsList className="w-full">
          <TabsTrigger value="paste" className="flex-1">
            <ClipboardPaste className="h-3.5 w-3.5" /> Paste
          </TabsTrigger>
          <TabsTrigger value="file" className="flex-1">
            <Upload className="h-3.5 w-3.5" /> Upload File
          </TabsTrigger>
        </TabsList>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <Field label="Company (optional)">
            <Input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="e.g. Acme Corp" />
          </Field>
          <Field label="Job Title (optional)">
            <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Backend Engineer" />
          </Field>
        </div>

        <TabsContent value="paste" className="mt-3">
          <Field label="Job Description">
            <Textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste the full job description here…"
              className="h-52"
            />
          </Field>
        </TabsContent>

        <TabsContent value="file" className="mt-3">
          <Field label="Job Description File (TXT, PDF, DOCX)">
            <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border bg-secondary/15 p-6 text-center hover:bg-secondary/25">
              <FileText className="h-6 w-6 text-primary" />
              <span className="text-xs text-muted-foreground/80">
                {file ? file.name : "Click to choose a TXT, PDF or DOCX file"}
              </span>
              <input
                type="file"
                accept={JD_ACCEPT_ATTR}
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
          </Field>
        </TabsContent>
      </Tabs>

      <Button onClick={submit} disabled={submitting} className="w-full cursor-pointer">
        {submitting ? <><Loader2 className="h-4 w-4 animate-spin" /> Adding…</> : "Add Job Description"}
      </Button>
    </div>
  )
}

export default JDUploadCard
