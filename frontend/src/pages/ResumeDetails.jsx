import { useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import {
  ArrowLeft,
  Eye,
  Download,
  Pencil,
  RefreshCw,
  CheckCircle2,
  Trash2,
  FileText,
} from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Card, CardContent } from "@/components/ui/Card"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { resumeService } from "@/services/resumeService"
import { useResumeResource } from "@/hooks/useResume"
import { formatFileSize, formatDateTime, fileTypeLabel } from "@/lib/helpers"
import {
  ResumeStatusBadge,
  FileTypeIcon,
} from "@/components/resume/ResumeBadges"
import ResumeUploadCard from "@/components/resume/ResumeUploadCard"
import RenameResumeDialog from "@/components/resume/RenameResumeDialog"
import DeleteConfirmationDialog from "@/components/resume/DeleteConfirmationDialog"

export const ResumeDetails = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  const { resume, loading, error, reload, retry } = useResumeResource(id)

  const [renameOpen, setRenameOpen] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [replaceOpen, setReplaceOpen] = useState(false)

  const handleDownload = async () => {
    try {
      await resumeService.download(resume.id, `${resume.resume_name}.${resume.file_type}`)
    } catch (err) {
      toast.error(err.message || "Failed to download resume.")
    }
  }

  const handleSetActive = async () => {
    try {
      await resumeService.setActive(resume.id)
      toast.success("This is now your active resume.")
      reload()
    } catch (err) {
      toast.error(err.message || "Failed to set active resume.")
    }
  }

  const handleRename = async (resumeId, name) => {
    await resumeService.rename(resumeId, name)
    toast.success("Resume renamed.")
    reload()
  }

  const handleConfirmDelete = async () => {
    setDeleteOpen(false)
    try {
      await resumeService.remove(resume.id)
      toast.success("Resume deleted.")
      navigate("/resume")
    } catch (err) {
      toast.error(err.message || "Failed to delete resume.")
    }
  }

  const handleReplaced = () => {
    setReplaceOpen(false)
    toast.success("Resume file replaced.")
    reload()
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Resume Details"
        description="View and manage this resume."
        items={[
          { label: "Dashboard", path: "/dashboard" },
          { label: "Resume", path: "/resume" },
          { label: resume?.resume_name || "Details" },
        ]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/resume")} className="cursor-pointer">
          <ArrowLeft className="h-3.5 w-3.5" /> Back
        </Button>
      </PageHeader>

      {error ? (
        <ErrorState title="Resume not found" message={error} onRetry={retry} />
      ) : loading ? (
        <DetailsSkeleton />
      ) : resume ? (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Summary card */}
          <Card className="lg:col-span-2">
            <CardContent className="pt-6">
              <div className="flex items-start gap-4">
                <FileTypeIcon fileType={resume.file_type} className="h-14 w-14" />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-bold text-foreground break-words">{resume.resume_name}</h2>
                    <ResumeStatusBadge active={resume.is_active} />
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground break-all">{resume.file_name}</p>
                </div>
              </div>

              <dl className="mt-6 grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3">
                <Field label="File type" value={fileTypeLabel(resume.file_type)} />
                <Field label="File size" value={formatFileSize(resume.file_size)} />
                <Field label="Status" value={resume.is_active ? "Active" : "Inactive"} />
                <Field label="Uploaded" value={formatDateTime(resume.uploaded_at)} />
                <Field label="Last updated" value={formatDateTime(resume.updated_at)} />
              </dl>
            </CardContent>
          </Card>

          {/* Actions card */}
          <Card className="h-fit">
            <CardContent className="pt-6 space-y-2">
              <h3 className="text-sm font-semibold text-foreground mb-3">Actions</h3>
              <Button variant="outline" className="w-full justify-start cursor-pointer" onClick={() => navigate(`/resume/${resume.id}/preview`)}>
                <Eye className="h-4 w-4" /> Preview
              </Button>
              <Button variant="outline" className="w-full justify-start cursor-pointer" onClick={handleDownload}>
                <Download className="h-4 w-4" /> Download
              </Button>
              <Button variant="outline" className="w-full justify-start cursor-pointer" onClick={() => setRenameOpen(true)}>
                <Pencil className="h-4 w-4" /> Rename
              </Button>
              <Button variant="outline" className="w-full justify-start cursor-pointer" onClick={() => setReplaceOpen(true)}>
                <RefreshCw className="h-4 w-4" /> Replace file
              </Button>
              {!resume.is_active && (
                <Button variant="outline" className="w-full justify-start cursor-pointer" onClick={handleSetActive}>
                  <CheckCircle2 className="h-4 w-4" /> Set as active
                </Button>
              )}
              <Button
                variant="outline"
                className="w-full justify-start cursor-pointer border-error/20 text-error hover:bg-error/10 hover:text-error"
                onClick={() => setDeleteOpen(true)}
              >
                <Trash2 className="h-4 w-4" /> Delete
              </Button>
            </CardContent>
          </Card>
        </div>
      ) : null}

      {/* Dialogs */}
      {resume && (
        <>
          <RenameResumeDialog
            open={renameOpen}
            onOpenChange={setRenameOpen}
            resume={resume}
            onRename={handleRename}
          />
          <DeleteConfirmationDialog
            open={deleteOpen}
            onOpenChange={setDeleteOpen}
            resume={resume}
            onConfirm={handleConfirmDelete}
          />
          <Dialog open={replaceOpen} onOpenChange={setReplaceOpen}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-primary" /> Replace resume file
                </DialogTitle>
                <DialogDescription>
                  Upload a new file for "{resume.resume_name}". The name and active status stay the same.
                </DialogDescription>
              </DialogHeader>
              <ResumeUploadCard resumeId={resume.id} onUploaded={handleReplaced} />
            </DialogContent>
          </Dialog>
        </>
      )}
    </div>
  )
}

const Field = ({ label, value }) => (
  <div>
    <dt className="text-xs text-muted-foreground">{label}</dt>
    <dd className="mt-0.5 text-sm font-medium text-foreground">{value}</dd>
  </div>
)

function DetailsSkeleton() {
  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <Skeleton className="h-14 w-14 rounded-lg" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-5 w-1/2" />
              <Skeleton className="h-3 w-1/3" />
            </div>
          </div>
          <div className="mt-6 grid grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-10 w-full" />
            ))}
          </div>
        </CardContent>
      </Card>
      <Card className="h-fit">
        <CardContent className="pt-6 space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-10 w-full" />
          ))}
        </CardContent>
      </Card>
    </div>
  )
}

export default ResumeDetails
