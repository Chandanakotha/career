// Mark-as-Applied toggle button. Creates/removes the application record.
import { useState } from "react"
import { Check, CircleCheck, Loader2, Undo2 } from "lucide-react"
import { Button } from "@/components/ui/Button"
import { toast } from "@/components/ui/Toast"

export const ApplyButton = ({ applied, applying, onToggle }) => {
  const [hovered, setHovered] = useState(false)

  const handle = async () => {
    try {
      await onToggle(!applied)
      toast.success(applied ? "Removed from your applications." : "Marked as applied.")
    } catch (err) {
      toast.error(err.message || "Action failed. Please try again.")
    }
  }

  if (applied) {
    return (
      <Button
        variant="outline"
        onClick={handle}
        disabled={applying}
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => setHovered(false)}
        className="cursor-pointer border-success/30 text-success hover:bg-error/10 hover:text-error hover:border-error/30"
      >
        {applying ? <Loader2 className="h-4 w-4 animate-spin" />
          : hovered ? <><Undo2 className="h-4 w-4" /> Unmark Applied</>
          : <><CircleCheck className="h-4 w-4" /> Applied</>}
      </Button>
    )
  }

  return (
    <Button onClick={handle} disabled={applying} className="cursor-pointer">
      {applying ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
      Mark as Applied
    </Button>
  )
}

export default ApplyButton
