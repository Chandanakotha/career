// Account deletion. Two locks on purpose: the password, and typing DELETE.
// The password is what the server actually enforces; the typed word is what stops
// a muscle-memory click. The dialog spells out exactly what disappears — a count
// of real records, not a vague warning.
import { useState } from "react"
import { AlertTriangle, Loader2 } from "lucide-react"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { toast } from "@/components/ui/Toast"
import { settingsService } from "@/services/settingsService"

const CONFIRM_WORD = "DELETE"

const LABELS = {
  resumes: "resumes",
  ats_reports: "ATS reports",
  job_descriptions: "job descriptions",
  applications: "applications",
  contacts: "contacts",
  campaigns: "campaigns",
}

export const DeleteAccountDialog = ({ open, onOpenChange, data = {}, onDeleted }) => {
  const [password, setPassword] = useState("")
  const [confirm, setConfirm] = useState("")
  const [busy, setBusy] = useState(false)

  const items = Object.entries(LABELS)
    .map(([key, label]) => ({ label, count: data[key] ?? 0 }))
    .filter((i) => i.count > 0)

  const ready = password && confirm === CONFIRM_WORD

  const submit = async () => {
    setBusy(true)
    try {
      await settingsService.deleteAccount(password)
      toast.success("Your account has been deleted.")
      onDeleted?.()
    } catch (err) {
      toast.error(err?.message || "Couldn't delete your account.")
    } finally {
      setBusy(false)
    }
  }

  const handleOpenChange = (value) => {
    if (!value) {
      setPassword("")
      setConfirm("")
    }
    onOpenChange?.(value)
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-sm text-error">
            <AlertTriangle className="h-4 w-4" />
            Delete your account
          </DialogTitle>
          <DialogDescription className="text-xs">
            This cannot be undone. Your account and everything in it will be permanently removed.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 py-1">
          {items.length > 0 && (
            <div className="rounded-lg border border-error/25 bg-error/5 p-3">
              <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-error">
                This will delete
              </p>
              <ul className="space-y-0.5">
                {items.map((i) => (
                  <li key={i.label} className="text-[11px] text-muted-foreground/90">
                    <span className="font-semibold tabular-nums text-foreground">{i.count}</span> {i.label}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor="delete-password" className="text-[11px] font-semibold text-foreground">
              Your password
            </label>
            <Input
              id="delete-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-9 text-xs"
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="delete-confirm" className="text-[11px] font-semibold text-foreground">
              Type <span className="font-mono text-error">{CONFIRM_WORD}</span> to confirm
            </label>
            <Input
              id="delete-confirm"
              value={confirm}
              placeholder={CONFIRM_WORD}
              onChange={(e) => setConfirm(e.target.value)}
              className="h-9 text-xs"
            />
          </div>
        </div>

        <DialogFooter className="gap-2 sm:gap-0">
          <Button variant="ghost" onClick={() => handleOpenChange(false)} disabled={busy} className="cursor-pointer">
            Keep my account
          </Button>
          <Button variant="destructive" onClick={submit} disabled={!ready || busy} className="cursor-pointer">
            {busy ? (
              <>
                <Loader2 className="mr-1.5 h-3.5 w-3.5 animate-spin" />
                Deleting…
              </>
            ) : (
              "Delete forever"
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default DeleteAccountDialog
