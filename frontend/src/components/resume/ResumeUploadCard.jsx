import { useState, useRef, useCallback } from "react"
import { UploadCloud, FileText, X, AlertCircle } from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { toast } from "@/components/ui/Toast"
import { resumeService, validateResumeFile } from "@/services/resumeService"
import { ACCEPT_ATTR } from "@/constants/api"
import { formatFileSize } from "@/lib/helpers"
import UploadProgress from "./UploadProgress"

/**
 * Reusable upload card with drag-and-drop, browse, client validation,
 * live progress, and success/error feedback.
 *
 * @param {(resume:object)=>void} onUploaded - called with the created resume
 * @param {number} resumeId - when provided, replaces this resume's file instead of creating a new one
 * @param {string} title
 */
export const ResumeUploadCard = ({ onUploaded, resumeId = null, title }) => {
  const isReplace = resumeId != null
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [file, setFile] = useState(null)
  const [resumeName, setResumeName] = useState("")
  const [error, setError] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [done, setDone] = useState(false)

  const pickFile = useCallback((selected) => {
    setError(null)
    setDone(false)
    const validationError = validateResumeFile(selected)
    if (validationError) {
      setError(validationError)
      setFile(null)
      return
    }
    setFile(selected)
    // Default the resume name to the file's base name (only for new uploads).
    if (!isReplace && !resumeName) {
      const base = selected.name.replace(/\.[^.]+$/, "")
      setResumeName(base)
    }
  }, [isReplace, resumeName])

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    const dropped = e.dataTransfer.files?.[0]
    if (dropped) pickFile(dropped)
  }, [pickFile])

  const handleInputChange = (e) => {
    const selected = e.target.files?.[0]
    if (selected) pickFile(selected)
    // reset so selecting the same file again re-triggers change
    e.target.value = ""
  }

  const clearFile = () => {
    setFile(null)
    setError(null)
    setProgress(0)
    setDone(false)
  }

  const handleSubmit = async () => {
    if (!file || uploading) return
    setUploading(true)
    setProgress(0)
    setError(null)
    try {
      const onProgress = (pct) => setProgress(pct)
      const result = isReplace
        ? await resumeService.replace(resumeId, file, { onProgress })
        : await resumeService.upload(file, {
            resumeName: resumeName.trim() || undefined,
            onProgress,
          })
      setProgress(100)
      setDone(true)
      toast.success(isReplace ? "Resume replaced successfully." : "Resume uploaded successfully.")
      onUploaded?.(result)
      // reset the picker for a possible next upload
      setFile(null)
      setResumeName("")
    } catch (err) {
      setError(err.message || "Upload failed. Please try again.")
      toast.error(err.message || "Upload failed. Please try again.")
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-4">
      {title && <h3 className="text-sm font-semibold text-foreground">{title}</h3>}

      {/* Drop zone */}
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload resume file"
        onClick={() => !uploading && inputRef.current?.click()}
        onKeyDown={(e) => {
          if ((e.key === "Enter" || e.key === " ") && !uploading) {
            e.preventDefault()
            inputRef.current?.click()
          }
        }}
        onDragOver={(e) => {
          e.preventDefault()
          if (!uploading) setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => !uploading && handleDrop(e)}
        className={cn(
          "flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 text-center transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
          dragging
            ? "border-primary bg-primary/5"
            : "border-border bg-card/30 hover:border-primary/50 hover:bg-card/50",
          uploading && "pointer-events-none opacity-60"
        )}
      >
        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary/10 text-primary mb-3">
          <UploadCloud className="h-6 w-6" />
        </div>
        <p className="text-sm font-medium text-foreground">
          Drag &amp; drop your resume here
        </p>
        <p className="text-xs text-muted-foreground/80 mt-1">
          or <span className="text-primary font-medium">browse files</span> — PDF or DOCX, up to 10 MB
        </p>
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT_ATTR}
          className="hidden"
          onChange={handleInputChange}
        />
      </div>

      {/* Validation error */}
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-error/20 bg-error/5 px-3 py-2 text-xs text-error animate-fade-in">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Selected file + name + progress */}
      {file && (
        <div className="space-y-3 rounded-lg border border-border bg-card p-4 animate-fade-in">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary text-primary shrink-0">
              <FileText className="h-5 w-5" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-foreground">{file.name}</p>
              <p className="text-xs text-muted-foreground">{formatFileSize(file.size)}</p>
            </div>
            {!uploading && (
              <button
                type="button"
                onClick={clearFile}
                aria-label="Remove selected file"
                className="text-muted-foreground hover:text-foreground p-1 rounded-md"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          {!isReplace && !uploading && (
            <div className="space-y-1.5">
              <label htmlFor="resume-name" className="text-xs font-medium text-secondary-foreground">
                Resume name
              </label>
              <Input
                id="resume-name"
                value={resumeName}
                onChange={(e) => setResumeName(e.target.value)}
                placeholder="e.g. Software Engineer Resume"
                maxLength={150}
              />
            </div>
          )}

          {(uploading || done) && (
            <UploadProgress value={progress} fileName={file?.name} done={done} />
          )}
        </div>
      )}

      {/* Submit */}
      {file && (
        <Button
          onClick={handleSubmit}
          disabled={uploading}
          className="w-full cursor-pointer"
        >
          <UploadCloud className="h-4 w-4" />
          {uploading
            ? "Uploading…"
            : isReplace
            ? "Replace Resume"
            : "Upload Resume"}
        </Button>
      )}
    </div>
  )
}

export default ResumeUploadCard
