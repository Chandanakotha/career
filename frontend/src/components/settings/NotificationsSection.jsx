// Notification preferences. Each switch saves on flip and reverts if the server
// refuses, so the UI never shows a setting that didn't actually stick.
import { useState } from "react"
import { Bell } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import NotificationSwitch from "@/components/settings/NotificationSwitch"
import { Separator } from "@/components/ui/Separator"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"

export const NotificationsSection = ({ notifications = {}, onChanged }) => {
  const [busy, setBusy] = useState(null)
  const options = notifications.options || []
  const prefs = notifications.preferences || {}

  const toggle = async (key, value) => {
    setBusy(key)
    try {
      const { notifications: updated } = await settingsService.updateNotifications({ [key]: value })
      onChanged?.(updated)
    } catch (err) {
      // No optimistic state to roll back — `prefs` still holds the server's
      // value, so the switch snaps back on its own.
      toast.error(err?.message || "Couldn't save that preference.")
    } finally {
      setBusy(null)
    }
  }

  return (
    <SettingsCard
      id="notifications"
      icon={Bell}
      title="Notifications"
      description="Choose what you want to hear about."
    >
      <div className="space-y-1">
        {options.map((option, i) => (
          <div key={option.key}>
            <NotificationSwitch
              option={option}
              checked={prefs[option.key]}
              disabled={busy === option.key}
              onToggle={toggle}
            />
            {i < options.length - 1 && <Separator className="my-1" />}
          </div>
        ))}
      </div>
    </SettingsCard>
  )
}

export default NotificationsSection
