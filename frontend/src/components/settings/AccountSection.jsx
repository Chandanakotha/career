// Account section: the email address and its two-step change flow.
//
// Step 1 needs the password, step 2 the code sent to the *new* address. The live
// address only changes at step 2, so a half-finished change leaves the account
// exactly as it was — the pending address is shown so it never looks like the
// change silently applied.
import { useState } from "react"
import { AtSign, Loader2, ShieldCheck, X } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { Badge } from "@/components/ui/Badge"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"

export const AccountSection = ({ account = {}, onEmailChanged, onChanged }) => {
  const [newEmail, setNewEmail] = useState("")
  const [password, setPassword] = useState("")
  const [code, setCode] = useState("")
  const [busy, setBusy] = useState(false)

  const pending = account.pending_email

  const request = async () => {
    setBusy(true)
    try {
      const { message } = await settingsService.requestEmailChange(newEmail, password)
      toast.success(message || "Verification code sent.")
      setPassword("")
      onChanged?.()
    } catch (err) {
      toast.error(err?.message || "Couldn't start the email change.")
    } finally {
      setBusy(false)
    }
  }

  const verify = async () => {
    setBusy(true)
    try {
      const result = await settingsService.verifyEmailChange(code)
      // The JWT subject is the email, so the old token stops working the moment
      // the address changes — swap in the new one before anything else fetches.
      onEmailChanged?.(result.access_token, result.user)
      toast.success("Email address updated.")
      setCode("")
      setNewEmail("")
    } catch (err) {
      toast.error(err?.message || "That code didn't work.")
    } finally {
      setBusy(false)
    }
  }

  const cancel = async () => {
    setBusy(true)
    try {
      await settingsService.cancelEmailChange()
      toast.success("Email change cancelled.")
      setCode("")
      onChanged?.()
    } catch (err) {
      toast.error(err?.message || "Couldn't cancel the change.")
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
        {account.is_verified ? (
          <Badge variant="success" className="text-[10px]">Verified</Badge>
        ) : (
          <Badge variant="warning" className="text-[10px]">Unverified</Badge>
        )}
      </div>

      {pending ? (
        <div className="space-y-3 rounded-lg border border-primary/25 bg-primary/5 p-3">
          <div className="flex items-start gap-2">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <p className="text-[11px] leading-relaxed text-muted-foreground/90">
              We sent a 6-digit code to <span className="font-semibold text-foreground">{pending}</span>.
              Your address stays <span className="font-semibold text-foreground">{account.email}</span> until
              you enter it.
            </p>
          </div>
          <div className="flex items-end gap-2">
            <div className="space-y-1.5">
              <label htmlFor="email-otp" className="text-[11px] font-semibold text-foreground">
                Verification code
              </label>
              <Input
                id="email-otp"
                value={code}
                inputMode="numeric"
                maxLength={6}
                placeholder="000000"
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
                className="h-9 w-32 text-center text-sm tracking-[0.3em]"
              />
            </div>
            <Button onClick={verify} disabled={busy || code.length !== 6} className="cursor-pointer">
              {busy ? <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" /> : null}
              Confirm
            </Button>
            <Button variant="ghost" onClick={cancel} disabled={busy} className="cursor-pointer">
              <X className="mr-1.5 h-3.5 w-3.5" />
              Cancel
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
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
              onClick={request}
              disabled={busy || !newEmail.trim() || !password}
              className="cursor-pointer"
            >
              {busy ? <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" /> : null}
              Send verification code
            </Button>
          </div>
        </div>
      )}
    </SettingsCard>
  )
}

export default AccountSection
