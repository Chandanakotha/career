import { useState, useEffect } from "react"
import { FileText, Download, FileWarning } from "lucide-react"
import { Button } from "@/components/ui/Button"
import { Spinner } from "@/components/ui/Spinner"
import ErrorState from "@/components/common/ErrorState"
import { resumeService } from "@/services/resumeService"
import { formatFileSize, formatDateTime, fileTypeLabel } from "@/lib/helpers"

/**
 * Renders a resume preview.
 *  - PDF  -> embedded in an <iframe> via an authenticated object URL.
 *  - DOCX -> metadata card with a download action (no conversion to PDF).
 *
 * @param {object} resume
 * @param {(resume:object)=>void} onDownload
 */
export const FilePreview = ({ resume, onDownload }) => {
  const isPdf = resume?.file_type === "pdf"
  const [state, setState] = useState({ loading: isPdf, url: null, error: null })

  useEffect(() => {
    if (!resume || !isPdf) return
    let objectUrl = null
    let cancelled = false

    resumeService
      .getPreview(resume.id)
      .then(({ url }) => {
        if (cancelled) {
          URL.revokeObjectURL(url)
          return
        }
        objectUrl = url
        setState({ loading: false, url, error: null })
      })
      .catch((err) => {
        if (!cancelled) setState({ loading: false, url: null, error: err.message })
      })

    return () => {
      cancelled = true
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [resume, isPdf])

  if (!resume) return null

  // ----- DOCX: metadata + download -----
  if (!isPdf) {
    return (
      <div className="flex flex-col items-center justify-center rounded-lg border border-border bg-card/40 p-10 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-xl bg-primary/10 text-primary mb-4">
          <FileText className="h-7 w-7" />
        </div>
        <h3 className="text-sm font-bold text-foreground">In-browser preview isn&apos;t available for Word files</h3>
        <p className="mt-1 max-w-sm text-xs text-muted-foreground/80 leading-relaxed">
          {fileTypeLabel(resume.file_type)} documents can&apos;t be rendered directly in the browser.
          Download the file to view it, or replace it with a PDF for inline preview.
        </p>
        <dl className="mt-5 grid w-full max-w-xs grid-cols-2 gap-x-4 gap-y-2 text-left text-xs">
          <dt className="text-muted-foreground">Type</dt>
          <dd className="text-foreground font-medium text-right">{fileTypeLabel(resume.file_type)}</dd>
          <dt className="text-muted-foreground">Size</dt>
          <dd className="text-foreground font-medium text-right">{formatFileSize(resume.file_size)}</dd>
          <dt className="text-muted-foreground">Uploaded</dt>
          <dd className="text-foreground font-medium text-right">{formatDateTime(resume.uploaded_at)}</dd>
        </dl>
        <Button onClick={() => onDownload?.(resume)} className="mt-6 cursor-pointer">
          <Download className="h-4 w-4" /> Download {fileTypeLabel(resume.file_type)}
        </Button>
      </div>
    )
  }

  // ----- PDF: inline iframe -----
  if (state.loading) {
    return (
      <div className="flex h-[70vh] items-center justify-center rounded-lg border border-border bg-card/40">
        <div className="flex flex-col items-center gap-3">
          <Spinner size="md" />
          <p className="text-xs text-muted-foreground/80">Loading preview…</p>
        </div>
      </div>
    )
  }

  if (state.error) {
    return (
      <div className="rounded-lg border border-border bg-card/40 p-6">
        <ErrorState
          title="Preview unavailable"
          message={state.error || "We couldn't load this resume preview."}
        />
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-card">
      <iframe
        title={`Preview of ${resume.resume_name}`}
        src={state.url}
        className="h-[75vh] w-full bg-white"
      />
      <div className="flex items-center justify-between gap-2 border-t border-border px-4 py-2.5 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <FileWarning className="h-3.5 w-3.5" />
          If the preview doesn&apos;t render, download the file instead.
        </span>
        <Button variant="outline" size="sm" onClick={() => onDownload?.(resume)} className="cursor-pointer">
          <Download className="h-3.5 w-3.5" /> Download
        </Button>
      </div>
    </div>
  )
}

export default FilePreview
