// Editable personal notes for an application.
import { useState } from "react"
import { Loader2, Save } from "lucide-react"
import { Textarea } from "@/components/ui/Textarea"
import { Button } from "@/components/ui/Button"

export const NotesEditor = ({ value, onSave }) => {
  const [notes, setNotes] = useState(value || "")
  const [saving, setSaving] = useState(false)

  // Re-sync local state when the incoming value changes (React-recommended
  // "adjust state during render" pattern — no effect).
  const [prevValue, setPrevValue] = useState(value)
  if (value !== prevValue) {
    setPrevValue(value)
    setNotes(value || "")
  }

  const dirty = (notes || "") !== (value || "")

  const handleSave = async () => {
    setSaving(true)
    try {
      await onSave(notes)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-2">
      <label className="text-xs font-semibold text-muted-foreground/80">Notes</label>
      <Textarea
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        placeholder="e.g. Interview on Monday, need to revise SQL…"
        className="h-24"
      />
      <div className="flex justify-end">
        <Button size="sm" onClick={handleSave} disabled={!dirty || saving} className="cursor-pointer">
          {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
          Save Notes
        </Button>
      </div>
    </div>
  )
}

export default NotesEditor
