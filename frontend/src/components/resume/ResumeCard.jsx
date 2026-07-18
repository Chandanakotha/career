import { Card } from "@/components/ui/Card"
import { formatFileSize, formatDate } from "@/lib/helpers"
import { ResumeStatusBadge, FileTypeIcon } from "./ResumeBadges"
import ResumeActionsMenu from "./ResumeActionsMenu"

/**
 * Card representation of a single resume (used on small screens / grid view).
 * Presentational: all actions are passed in as callbacks.
 */
export const ResumeCard = ({
  resume,
  onOpen,
  onPreview,
  onDownload,
  onRename,
  onReplace,
  onSetActive,
  onDelete,
}) => {
  return (
    <Card className="p-4">
      <div className="flex items-start gap-3">
        <FileTypeIcon fileType={resume.file_type} />
        <div className="min-w-0 flex-1">
          <button
            type="button"
            onClick={() => onOpen?.(resume)}
            className="block max-w-full truncate text-left text-sm font-semibold text-foreground hover:text-primary transition-colors cursor-pointer"
            title={resume.resume_name}
          >
            {resume.resume_name}
          </button>
          <p className="mt-0.5 text-xs text-muted-foreground">
            {resume.file_type?.toUpperCase()} · {formatFileSize(resume.file_size)}
          </p>
        </div>
        <ResumeActionsMenu
          resume={resume}
          onPreview={onPreview}
          onDownload={onDownload}
          onRename={onRename}
          onReplace={onReplace}
          onSetActive={onSetActive}
          onDelete={onDelete}
        />
      </div>
      <div className="mt-4 flex items-center justify-between border-t border-border/40 pt-3">
        <span className="text-xs text-muted-foreground">Uploaded {formatDate(resume.uploaded_at)}</span>
        <ResumeStatusBadge active={resume.is_active} />
      </div>
    </Card>
  )
}

export default ResumeCard
