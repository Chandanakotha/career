// Account section: the sign-in email address and its change flow.
//
// The change is a single, password-authorized step — no email is sent (this app
// has no mailer). Because the JWT subject is the email, a successful change
// revokes the old token and returns a fresh one, which is swapped in immediately.
import { useState } from "react"
import { AtSign, Loader2 } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"

export const AccountSection = ({ account = {}, onEmailChanged }) => {
  const [newEmail, setNewEmail] = useState("")
  const [password, setPassword] = useState("")
  const [busy, setBusy] = useState(false)

  const change = async () => {
    setBusy(true)
    try {
      const result = await settingsService.changeEmail(newEmail, password)
      // The JWT subject is the email, so the old token stops working the moment
      // the address changes — swap in the new one before anything else fetches.
      onEmailChanged?.(result.access_token, result.user)
      toast.success("Email address updated.")
      setNewEmail("")
      setPassword("")
    } catch (err) {
      toast.error(err?.message || "Couldn't change the email address.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <SettingsCard
      id="account"
      icon={AtSign}
      title="Account"
      description="Your sign-in email address."
    >
      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border/60 bg-muted/30 p-3">
        <span className="text-xs font-bold text-foreground">{account.email}</span>
      </div>

      <div className="space-y-3">
        <p className="text-[11px] text-muted-foreground/70">
          Changing your email updates it right away (no confirmation email) and signs
          you out of other devices.
        </p>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div className="space-y-1.5">
            <label htmlFor="new-email" className="text-[11px] font-semibold text-foreground">
              New email address
            </label>
            <Input
              id="new-email"
              type="email"
              value={newEmail}
              placeholder="you@newdomain.com"
              onChange={(e) => setNewEmail(e.target.value)}
              className="h-9 text-xs"
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="email-password" className="text-[11px] font-semibold text-foreground">
              Current password
            </label>
            <Input
              id="email-password"
              type="password"
              value={password}
              placeholder="••••••••"
              autoComplete="current-password"
              onChange={(e) => setPassword(e.target.value)}
              className="h-9 text-xs"
            />
          </div>
        </div>
        <div className="flex justify-end">
          <Button
            onClick={change}
            disabled={busy || !newEmail.trim() || !password}
            className="cursor-pointer"
          >
            {busy ? <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" /> : null}
            Change email
          </Button>
        </div>
      </div>
    </SettingsCard>
  )
}

export default AccountSection
