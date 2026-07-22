// Campaign progress: totals, progress bar, percentage, remaining today, ETA, and
// the Send / Pause / Resume / Stop controls.
import { useState } from "react"
import { Send, Pause, Play, Square, Loader2 } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"
import { emailService } from "@/services/emailService"
import { BULK_SEND_OPTIONS } from "@/constants/api"

function Stat({ label, value, accent }) {
  return (
    <div className="rounded-lg border border-border/50 bg-card/50 p-2.5 text-center">
      <p className={`text-lg font-bold leading-none ${accent || "text-foreground"}`}>{value}</p>
      <p className="mt-1 text-[10px] text-muted-foreground/70">{label}</p>
    </div>
  )
}

export const ProgressCard = ({ progress, templateExists, gmailConnected, onChanged }) => {
  const [busy, setBusy] = useState(null)
  const [sendCount, setSendCount] = useState(BULK_SEND_OPTIONS[0].value)
  const p = progress || {}
  const paused = p.paused

  const run = async (action, fn, okMsg) => {
    setBusy(action)
    try {
      const res = await fn()
      toast.success(res?.message || okMsg)
      onChanged?.()
    } catch (err) {
      toast.error(err.message || "Action failed.")
    } finally {
      setBusy(null)
    }
  }

  const canSend = templateExists && gmailConnected && !busy && p.pending !== 0

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-sm">Campaign Progress</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Progress bar */}
        <div>
          <div className="mb-1 flex items-baseline justify-between text-xs">
            <span className="text-muted-foreground/70">{p.sent ?? 0} / {p.total_contacts ?? 0} processed</span>
            <span className="font-bold text-foreground">{p.percentage ?? 0}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-secondary">
            <div className="h-full rounded-full bg-primary" style={{ width: `${p.percentage ?? 0}%`, transition: "width 500ms ease" }} />
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
          <Stat label="Total" value={p.total_contacts ?? 0} />
          <Stat label="Pending" value={p.pending ?? 0} accent="text-muted-foreground" />
          <Stat label="Sent" value={p.sent ?? 0} accent="text-success" />
          <Stat label="Failed" value={p.failed ?? 0} accent="text-error" />
          <Stat label="Remaining Today" value={p.remaining_today ?? 0} accent="text-primary" />
        </div>

        <p className="text-[11px] text-muted-foreground/60">
          Daily limit {p.daily_limit ?? 0}.{" "}
          {p.pending > 0 ? `~${p.estimated_days_to_complete} day(s) to finish at this rate.` : "All contacts processed."}
        </p>

        {/* Number of emails to send (bulk-send count) */}
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="bulk-send-count" className="text-[11px] font-semibold text-muted-foreground/80">
            Number of emails to send
          </label>
          <select
            id="bulk-send-count"
            value={sendCount ?? "all"}
            onChange={(e) => setSendCount(e.target.value === "all" ? null : Number(e.target.value))}
            disabled={!!busy}
            className="h-8 rounded-md border border-border bg-card px-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary disabled:opacity-50 cursor-pointer"
          >
            {BULK_SEND_OPTIONS.map((opt) => (
              <option key={opt.label} value={opt.value ?? "all"}>{opt.label}</option>
            ))}
          </select>
          <span className="text-[11px] text-muted-foreground/60">
            (up to the daily limit of {p.daily_limit ?? 0})
          </span>
        </div>

        {/* Controls */}
        <div className="flex flex-wrap gap-2">
          {!paused ? (
            <>
              <Button onClick={() => run("send", () => emailService.send(sendCount), "Emails sent.")} disabled={!canSend} className="cursor-pointer">
                {busy === "send" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />} Send Now
              </Button>
              <Button variant="outline" onClick={() => run("pause", emailService.pause, "Paused.")} disabled={busy} className="cursor-pointer">
                <Pause className="h-4 w-4" /> Pause
              </Button>
            </>
          ) : (
            <Button onClick={() => run("resume", emailService.resume, "Resumed.")} disabled={busy} className="cursor-pointer">
              {busy === "resume" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />} Resume
            </Button>
          )}
          <Button variant="outline" onClick={() => run("stop", emailService.stop, "Stopped.")} disabled={busy} className="cursor-pointer border-error/30 text-error hover:bg-error/10">
            <Square className="h-4 w-4" /> Stop
          </Button>
        </div>
        {!templateExists && <p className="text-[11px] text-warning">Create an email template before sending.</p>}
        {templateExists && !gmailConnected && (
          <p className="text-[11px] text-warning">Connect your Gmail account above before sending.</p>
        )}
      </CardContent>
    </Card>
  )
}

export default ProgressCard
