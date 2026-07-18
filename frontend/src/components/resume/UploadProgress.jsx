import { Progress } from "@/components/ui/Progress"
import { Loader2, CheckCircle2 } from "lucide-react"

/**
 * Determinate upload progress bar with a status line.
 * @param {number} value - 0..100
 * @param {string} fileName
 * @param {boolean} done
 */
export const UploadProgress = ({ value = 0, fileName, done = false }) => {
  return (
    <div className="w-full space-y-2 animate-fade-in">
      <div className="flex items-center justify-between text-xs">
        <span className="flex items-center gap-1.5 text-secondary-foreground truncate">
          {done ? (
            <CheckCircle2 className="h-3.5 w-3.5 text-success shrink-0" />
          ) : (
            <Loader2 className="h-3.5 w-3.5 text-primary animate-spin shrink-0" />
          )}
          <span className="truncate">{fileName || "Uploading…"}</span>
        </span>
        <span className="font-semibold text-muted-foreground tabular-nums">{value}%</span>
      </div>
      <Progress value={value} />
    </div>
  )
}

export default UploadProgress
