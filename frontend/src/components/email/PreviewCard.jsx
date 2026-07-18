// Live preview of the template rendered with sample values. Placeholders are
// resolved client-side so the preview updates instantly while typing.
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { Eye } from "lucide-react"

const SAMPLE = { name: "Alex Doe", company: "Acme Corp", job_title: "Recruiter" }

function render(text) {
  return (text || "").replace(/\{\{\s*(\w+)\s*\}\}/g, (_, key) => SAMPLE[key.toLowerCase()] ?? "")
}

export const PreviewCard = ({ subject, body, signature }) => {
  const fullBody = signature ? `${render(body)}\n\n${render(signature)}` : render(body)
  return (
    <Card className="lg:sticky lg:top-4">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Eye className="h-4 w-4 text-primary" /> Live Preview
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="rounded-lg border border-border/50 bg-background/40 p-4">
          <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground/60">Subject</p>
          <p className="mb-4 text-sm font-semibold text-foreground break-words">{render(subject) || <span className="text-muted-foreground/50">No subject</span>}</p>
          <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground/60">Body</p>
          <p className="whitespace-pre-wrap text-xs text-foreground/90 break-words">{fullBody || <span className="text-muted-foreground/50">No content</span>}</p>
        </div>
        <p className="mt-2 text-[11px] text-muted-foreground/60">Preview uses sample values ({SAMPLE.name}, {SAMPLE.company}).</p>
      </CardContent>
    </Card>
  )
}

export default PreviewCard
