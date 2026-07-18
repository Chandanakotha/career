import { FileText, FileType2 } from "lucide-react"
import { Badge } from "@/components/ui/Badge"
import { fileTypeLabel } from "@/lib/helpers"

/** Coloured badge showing whether a resume is the active one. */
export const ResumeStatusBadge = ({ active }) =>
  active ? (
    <Badge variant="success">Active</Badge>
  ) : (
    <Badge variant="secondary">Inactive</Badge>
  )

/** Small badge with a file-type icon + label (PDF / DOCX). */
export const FileTypeBadge = ({ fileType }) => (
  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-secondary-foreground">
    {fileType === "pdf" ? (
      <FileText className="h-3.5 w-3.5 text-error" />
    ) : (
      <FileType2 className="h-3.5 w-3.5 text-primary" />
    )}
    {fileTypeLabel(fileType)}
  </span>
)

/** Square icon tile used in cards/lists. */
export const FileTypeIcon = ({ fileType, className = "" }) => (
  <div
    className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-secondary ${className}`}
  >
    {fileType === "pdf" ? (
      <FileText className="h-5 w-5 text-error" />
    ) : (
      <FileType2 className="h-5 w-5 text-primary" />
    )}
  </div>
)
