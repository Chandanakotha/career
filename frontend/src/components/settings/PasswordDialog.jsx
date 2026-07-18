// Password change dialog. The server enforces the real rules (correct current
// password, minimum length, must differ) — this only catches the mistakes it can
// see locally, so the user isn't told something the server would disagree with.
import { useState } from "react"
import { KeyRound, Loader2 } from "lucide-react"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"

const MIN_LENGTH = 6

export const PasswordDialog = ({ open, onOpenChange, onChanged }) => {
  const [current, setCurrent] = useState("")
  const [next, setNext] = useState("")
  const [confirm, setConfirm] = useState("")
  const [busy, setBusy] = useState(false)

  const reset = () => {
    setCurrent("")
    setNext("")
    setConfirm("")
  }

  const mismatch = confirm.length > 0 && next !== confirm
  const tooShort = next.length > 0 && next.length < MIN_LENGTH
  const ready = current && next.length >= MIN_LENGTH && next === confirm

  const submit = async () => {
    setBusy(true)
    try {
      const result = await settingsService.changePassword(current, next)
      // Changing the password signs every other device out; the server hands
      // back a fresh token so *this* one survives.
      onChanged?.(result.access_token, result.user)
      toast.success("Password updated. Other devices have been signed out.")
      reset()
      onOpenChange?.(false)
    } catch (err) {
      toast.error(err?.message || "Couldn't change your password.")
    } finally {
      setBusy(false)
    }
  }

  const handleOpenChange = (value) => {
    if (!value) reset()
    onOpenChange?.(value)
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-sm">
            <KeyRound className="h-4 w-4 text-primary" />
            Change password
          </DialogTitle>
          <DialogDescription className="text-xs">
            You'll stay signed in here. Every other device will be signed out.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 py-1">
          <div className="space-y-1.5">
            <label htmlFor="current-password" className="text-[11px] font-semibold text-foreground">
              Current password
            </label>
            <Input
              id="current-password"
              type="password"
              autoComplete="current-password"
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
              className="h-9 text-xs"
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="new-password" className="text-[11px] font-semibold text-foreground">
              New password
            </label>
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              value={next}
              onChange={(e) => setNext(e.target.value)}
              className="h-9 text-xs"
            />
            {tooShort && (
              <p className="text-[10px] text-error">At least {MIN_LENGTH} characters.</p>
            )}
          </div>
          <div className="space-y-1.5">
            <label htmlFor="confirm-password" className="text-[11px] font-semibold text-foreground">
              Confirm new password
            </label>
            <Input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              className="h-9 text-xs"
            />
            {mismatch && <p className="text-[10px] text-error">Those don't match.</p>}
          </div>
        </div>

        <DialogFooter className="gap-2 sm:gap-0">
          <Button variant="ghost" onClick={() => handleOpenChange(false)} disabled={busy} className="cursor-pointer">
            Cancel
          </Button>
          <Button onClick={submit} disabled={!ready || busy} className="cursor-pointer">
            {busy ? (
              <>
                <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                Updating…
              </>
            ) : (
              "Update password"
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default PasswordDialog
