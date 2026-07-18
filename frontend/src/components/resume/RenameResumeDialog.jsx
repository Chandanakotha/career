import { useState } from "react"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/Dialog"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"

/**
 * Inner form. Mounted fresh per resume (via `key`) so its state initializes
 * from the resume's current name without a sync-in-effect.
 */
const RenameForm = ({ resume, onRename, onClose }) => {
  const [name, setName] = useState(resume?.resume_name || "")
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  const handleSave = async () => {
    const trimmed = name.trim()
    if (!trimmed) {
      setError("Resume name cannot be empty.")
      return
    }
    setSaving(true)
    setError(null)
    try {
      await onRename(resume.id, trimmed)
      onClose()
    } catch (err) {
      setError(err.message || "Failed to rename resume.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <div className="space-y-1.5">
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Resume name"
          maxLength={150}
          autoFocus
          onKeyDown={(e) => {
            if (e.key === "Enter") handleSave()
          }}
        />
        {error && <p className="text-xs text-error">{error}</p>}
      </div>
      <DialogFooter className="gap-2 sm:gap-0">
        <Button variant="ghost" onClick={onClose} className="cursor-pointer">
          Cancel
        </Button>
        <Button onClick={handleSave} disabled={saving} className="cursor-pointer">
          {saving ? "Saving…" : "Save"}
        </Button>
      </DialogFooter>
    </>
  )
}

/**
 * Dialog to rename a resume.
 * @param {boolean} open
 * @param {(open:boolean)=>void} onOpenChange
 * @param {object|null} resume
 * @param {(id:number, name:string)=>Promise<void>} onRename
 */
export const RenameResumeDialog = ({ open, onOpenChange, resume, onRename }) => {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>Rename resume</DialogTitle>
          <DialogDescription>Give this resume a clear, recognizable name.</DialogDescription>
        </DialogHeader>
        {resume && (
          <RenameForm
            key={resume.id}
            resume={resume}
            onRename={onRename}
            onClose={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

export default RenameResumeDialog
