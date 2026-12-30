// Email Campaign settings. These write straight through to the email campaign modules
// that read them (the scheduler config and the email template), so what's set
// here is what the campaign actually uses — there is no separate copy.
import { useState } from "react"
import { Mail, Loader2, Save } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { Textarea } from "@/components/ui/Textarea"
import { Switch } from "@/components/ui/Switch"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"
import { DAILY_LIMIT_OPTIONS } from "@/constants/api"

// A small, honest list: these are offsets the scheduler compares as strings.
const TIMEZONES = [
  "UTC", "Asia/Kolkata", "Europe/London", "Europe/Berlin",
  "America/New_York", "America/Chicago", "America/Los_Angeles",
  "Asia/Singapore", "Australia/Sydney",
]

const FIELDS = ["daily_limit", "send_time", "timezone", "scheduler_enabled", "sender_name", "signature"]

function toForm(campaign = {}) {
  return {
    daily_limit: String(campaign.daily_limit ?? 30),
    send_time: campaign.send_time ?? "09:00",
    timezone: campaign.timezone ?? "UTC",
    scheduler_enabled: Boolean(campaign.scheduler_enabled),
    sender_name: campaign.sender_name ?? "",
    signature: campaign.signature ?? "",
  }
}

export const EmailCampaignSection = ({ campaign = {}, onChanged }) => {
  const [form, setForm] = useState(() => toForm(campaign))
  const [saving, setSaving] = useState(false)

  const initial = toForm(campaign)
  const dirty = FIELDS.some((k) => form[k] !== initial[k])
  const set = (key, value) => setForm((s) => ({ ...s, [key]: value }))

  const save = async () => {
    setSaving(true)
    try {
      const changed = {}
      FIELDS.forEach((k) => {
        if (form[k] === initial[k]) return
        changed[k] = k === "daily_limit" ? Number(form[k]) : form[k]
      })
      const { preferences } = await settingsService.updatePreferences(changed)
      onChanged?.(preferences)
      toast.success("Email campaign settings saved.")
    } catch (err) {
      toast.error(err?.message || "Couldn't save those settings.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <SettingsCard
      id="email-campaign"
      icon={Mail}
      title="Email Campaign"
      description="Defaults used by your cold email campaigns."
    >
      <div className="flex items-center justify-between gap-4">
        <div className="space-y-0.5">
          <p className="text-xs font-bold text-foreground">Scheduled sending</p>
          <p className="text-[10px] text-muted-foreground/75">
            Send automatically once a day at your chosen time.
          </p>
        </div>
        <Switch
          checked={form.scheduler_enabled}
          onCheckedChange={(v) => set("scheduler_enabled", v)}
          className="cursor-pointer"
        />
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        <div className="space-y-1.5">
          <span className="text-[11px] font-semibold text-foreground">Daily email limit</span>
          <Select value={form.daily_limit} onValueChange={(v) => set("daily_limit", v)}>
            <SelectTrigger className="h-9 w-full text-xs"><SelectValue /></SelectTrigger>
            <SelectContent>
              {DAILY_LIMIT_OPTIONS.map((n) => (
                <SelectItem key={n} value={String(n)}>{n} per day</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1.5">
          <label htmlFor="send-time" className="text-[11px] font-semibold text-foreground">
            Scheduled send time
          </label>
          <Input
            id="send-time"
            type="time"
            value={form.send_time}
            onChange={(e) => set("send_time", e.target.value)}
            className="h-9 text-xs"
          />
        </div>
        <div className="space-y-1.5">
          <span className="text-[11px] font-semibold text-foreground">Time zone</span>
          <Select value={form.timezone} onValueChange={(v) => set("timezone", v)}>
            <SelectTrigger className="h-9 w-full text-xs"><SelectValue /></SelectTrigger>
            <SelectContent>
              {TIMEZONES.map((tz) => <SelectItem key={tz} value={tz}>{tz}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-1.5">
        <label htmlFor="sender-name" className="text-[11px] font-semibold text-foreground">
          Default sender name
        </label>
        <Input
          id="sender-name"
          value={form.sender_name}
          placeholder="Jordan Blake"
          maxLength={80}
          onChange={(e) => set("sender_name", e.target.value)}
          className="h-9 text-xs"
        />
        <p className="text-[10px] text-muted-foreground/70">
          Shown as the sender's name. The address itself is set by your email provider.
        </p>
      </div>

      <div className="space-y-1.5">
        <label htmlFor="signature" className="text-[11px] font-semibold text-foreground">
          Default email signature
        </label>
        <Textarea
          id="signature"
          value={form.signature}
          rows={4}
          placeholder={"Best regards,\nJordan Blake"}
          onChange={(e) => set("signature", e.target.value)}
          className="text-xs"
        />
        <p className="text-[10px] text-muted-foreground/70">
          Appended to every outreach email, below the body.
        </p>
      </div>

      <div className="flex justify-end">
        <Button onClick={save} disabled={!dirty || saving} className="cursor-pointer">
          {saving ? (
            <>
              <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
              Saving…
            </>
          ) : (
            <>
              <Save className="mr-1.5 h-3.5 w-3.5" />
              Save campaign settings
            </>
          )}
        </Button>
      </div>
    </SettingsCard>
  )
}

export default EmailCampaignSection
