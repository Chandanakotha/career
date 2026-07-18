// What's already ATS-friendly — the passing checks, shown as green highlights.
import { CheckCircle2 } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"

export const Strengths = ({ strengths = [] }) => {
  if (!strengths.length) return null
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm text-success">
          <CheckCircle2 className="h-4 w-4" /> Strengths
          <span className="text-xs font-normal text-muted-foreground/60">{strengths.length}</span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid gap-2 sm:grid-cols-2">
          {strengths.map((s, i) => (
            <div key={i} className="flex items-start gap-2 rounded-md border border-success/15 bg-success/5 p-2.5">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-success" />
              <div className="min-w-0">
                <p className="text-xs font-semibold text-foreground">{s.title}</p>
                <p className="mt-0.5 text-[11px] text-muted-foreground/80 break-words">{s.detail}</p>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

export default Strengths
