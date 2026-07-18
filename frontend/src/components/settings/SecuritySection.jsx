// Security section: password, last login, the current session, and sign-out.
//
// Sessions are stateless JWTs, so there is no device list to show. Rather than
// invent one, this states plainly what it can and can't do: describe *this*
// session, and revoke everything at once.
import { useState } from "react"
import { ShieldCheck, KeyRound, LogOut, MonitorSmartphone, Clock } from "lucide-react"
import SettingsCard from "@/components/settings/SettingsCard"
import PasswordDialog from "@/components/settings/PasswordDialog"
import ConfirmationDialog from "@/components/common/ConfirmationDialog"
import { Button } from "@/components/ui/Button"
import { Separator } from "@/components/ui/Separator"
import { Badge } from "@/components/ui/Badge"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"

const when = (value) => (value ? new Date(value).toLocaleString() : "—")

export const SecuritySection = ({ security = {}, onTokenChanged, onLoggedOut }) => {
  const [passwordOpen, setPasswordOpen] = useState(false)
  const [confirmLogoutAll, setConfirmLogoutAll] = useState(false)

  const session = security.current_session || {}

  const logoutAll = async () => {
    try {
      await settingsService.logoutAll()
      toast.success("Signed out of all devices.")
      // This session is revoked too — drop the token and return to sign-in.
      onLoggedOut?.()
    } catch (err) {
      toast.error(err?.message || "Couldn't sign out everywhere.")
    }
  }

  return (
    <SettingsCard
      id="security"
      icon={ShieldCheck}
      title="Security"
      description="Your password and active sessions."
    >
      {/* Password */}
      <div className="flex items-center justify-between gap-4">
        <div className="space-y-0.5">
          <p className="text-xs font-bold text-foreground">Password</p>
          <p className="text-[10px] text-muted-foreground/75">
            Changing it signs out every other device.
          </p>
        </div>
        <Button size="sm" variant="outline" onClick={() => setPasswordOpen(true)} className="cursor-pointer">
          <KeyRound className="mr-1.5 h-3.5 w-3.5" />
          Change
        </Button>
      </div>

      <Separator />

      {/* Sessions */}
      <div className="space-y-3">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div className="rounded-lg border border-border/60 bg-muted/30 p-3">
            <span className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              <Clock className="h-3 w-3" />
              Last login
            </span>
            <span className="mt-1 block text-xs text-foreground">{when(security.last_login_at)}</span>
          </div>
          <div className="rounded-lg border border-border/60 bg-muted/30 p-3">
            <span className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              <MonitorSmartphone className="h-3 w-3" />
              This session
              <Badge variant="success" className="ml-1 px-1.5 py-0 text-[9px]">Active</Badge>
            </span>
            <span className="mt-1 block text-xs text-foreground">
              Signed in {when(session.issued_at)}
            </span>
            <span className="block text-[10px] text-muted-foreground/70">
              Expires {when(session.expires_at)}
            </span>
          </div>
        </div>

        {security.can_list_devices === false && (
          <p className="text-[10px] leading-relaxed text-muted-foreground/70">
            Individual devices can't be listed or signed out on their own — sessions aren't stored on
            the server. Signing out everywhere revokes them all at once, including this one.
          </p>
        )}

        <div className="flex justify-end">
          <Button
            size="sm"
            variant="outline"
            onClick={() => setConfirmLogoutAll(true)}
            className="cursor-pointer border-error/30 text-error hover:bg-error/10"
          >
            <LogOut className="mr-1.5 h-3.5 w-3.5" />
            Sign out of all devices
          </Button>
        </div>
      </div>

      <PasswordDialog open={passwordOpen} onOpenChange={setPasswordOpen} onChanged={onTokenChanged} />
      <ConfirmationDialog
        open={confirmLogoutAll}
        onOpenChange={setConfirmLogoutAll}
        title="Sign out of all devices?"
        description="Every signed-in device will be logged out, including this one. You'll need to sign in again."
        confirmText="Sign out everywhere"
        variant="destructive"
        onConfirm={logoutAll}
      />
    </SettingsCard>
  )
}

export default SecuritySection
