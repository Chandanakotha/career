import {
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "@/components/ui/Table"
import { formatFileSize, formatDate } from "@/lib/helpers"
import { ResumeStatusBadge, FileTypeBadge, FileTypeIcon } from "./ResumeBadges"
import ResumeActionsMenu from "./ResumeActionsMenu"

/**
 * Table view of resumes with columns: Name, Type, Size, Upload Date, Status,
 * Actions. Wrapped in an overflow container so it scrolls horizontally on
 * narrow screens.
 */
export const ResumeListTable = ({
  resumes,
  onOpen,
  onPreview,
  onDownload,
  onRename,
  onReplace,
  onSetActive,
  onDelete,
}) => {
  return (
    <div className="rounded-lg border border-border bg-card overflow-hidden">
      <div className="w-full overflow-x-auto">
        <Table className="min-w-[720px]">
          <TableHeader>
            <TableRow>
              <TableHead>Resume Name</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Size</TableHead>
              <TableHead>Upload Date</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {resumes.map((resume) => (
              <TableRow key={resume.id}>
                <TableCell>
                  <div className="flex items-center gap-3">
                    <FileTypeIcon fileType={resume.file_type} />
                    <button
                      type="button"
                      onClick={() => onOpen?.(resume)}
                      className="max-w-[240px] truncate text-left font-medium text-foreground hover:text-primary transition-colors cursor-pointer"
                      title={resume.resume_name}
                    >
                      {resume.resume_name}
                    </button>
                  </div>
                </TableCell>
                <TableCell>
                  <FileTypeBadge fileType={resume.file_type} />
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {formatFileSize(resume.file_size)}
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {formatDate(resume.uploaded_at)}
                </TableCell>
                <TableCell>
                  <ResumeStatusBadge active={resume.is_active} />
                </TableCell>
                <TableCell className="text-right">
                  <ResumeActionsMenu
                    resume={resume}
                    onPreview={onPreview}
                    onDownload={onDownload}
                    onRename={onRename}
                    onReplace={onReplace}
                    onSetActive={onSetActive}
                    onDelete={onDelete}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}

export default ResumeListTable
