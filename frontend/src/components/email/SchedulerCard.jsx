// Scheduler settings: enable/disable, send time, timezone, daily limit.
import { useState } from "react"
import { Clock, Loader2, Save } from "lucide-react"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card"
import { Input } from "@/components/ui/Input"
import { Switch } from "@/components/ui/Switch"
import { Button } from "@/components/ui/Button"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { toast } from "@/components/ui/Toast"
import { emailService } from "@/services/emailService"
import { DAILY_LIMIT_OPTIONS } from "@/constants/api"

const TIMEZONES = ["UTC", "America/New_York", "America/Los_Angeles", "Europe/London", "Asia/Kolkata", "Asia/Singapore"]

export const SchedulerCard = ({ scheduler, onSaved }) => {
  const [form, setForm] = useState({
    scheduler_enabled: scheduler?.scheduler_enabled || false,
    send_time: scheduler?.send_time || "09:00",
    timezone: scheduler?.timezone || "UTC",
    daily_limit: scheduler?.daily_limit || 30,
  })
  const [saving, setSaving] = useState(false)

  const [prev, setPrev] = useState(scheduler)
  if (scheduler !== prev) {
    setPrev(scheduler)
    if (scheduler) setForm({
      scheduler_enabled: scheduler.scheduler_enabled, send_time: scheduler.send_time,
      timezone: scheduler.timezone, daily_limit: scheduler.daily_limit,
    })
  }

  const save = async () => {
    setSaving(true)
    try {
      await emailService.updateSchedule(form)
      toast.success("Scheduler settings saved.")
      onSaved?.()
    } catch (err) {
      toast.error(err.message || "Failed to save scheduler settings.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-sm"><Clock className="h-4 w-4 text-primary" /> Scheduler</CardTitle>
        <CardDescription>Automatically send once per day at your chosen time.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-foreground">Enable scheduler</span>
          <Switch checked={form.scheduler_enabled} onCheckedChange={(v) => setForm((f) => ({ ...f, scheduler_enabled: v }))} />
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-muted-foreground/80">Send Time</label>
            <Input type="time" value={form.send_time} onChange={(e) => setForm((f) => ({ ...f, send_time: e.target.value }))} />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-muted-foreground/80">Time Zone</label>
            <Select value={form.timezone} onValueChange={(v) => setForm((f) => ({ ...f, timezone: v }))}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>{TIMEZONES.map((t) => <SelectItem key={t} value={t}>{t}</SelectItem>)}</SelectContent>
            </Select>
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-muted-foreground/80">Daily Email Limit</label>
          <Select value={String(form.daily_limit)} onValueChange={(v) => setForm((f) => ({ ...f, daily_limit: Number(v) }))}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>{DAILY_LIMIT_OPTIONS.map((n) => <SelectItem key={n} value={String(n)}>{n} per day</SelectItem>)}</SelectContent>
          </Select>
        </div>

        <div className="flex justify-end">
          <Button onClick={save} disabled={saving} className="cursor-pointer">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Save
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

export default SchedulerCard
