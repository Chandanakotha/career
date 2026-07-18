import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { UploadCloud, Search, FileText } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import EmptyState from "@/components/common/EmptyState"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { useResumeList } from "@/hooks/useResume"
import { resumeService } from "@/services/resumeService"
import ResumeListTable from "@/components/resume/ResumeListTable"
import ResumeCard from "@/components/resume/ResumeCard"
import ResumeUploadCard from "@/components/resume/ResumeUploadCard"
import RenameResumeDialog from "@/components/resume/RenameResumeDialog"
import DeleteConfirmationDialog from "@/components/resume/DeleteConfirmationDialog"

export const Resume = () => {
  const navigate = useNavigate()
  const {
    resumes,
    total,
    loading,
    error,
    search,
    setSearch,
    refresh,
    setActive,
    remove,
    rename,
  } = useResumeList()

  const [renameTarget, setRenameTarget] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [replaceTarget, setReplaceTarget] = useState(null)

  // ----- action handlers (shared by table + cards) -----
  const handleOpen = (resume) => navigate(`/resume/${resume.id}`)
  const handlePreview = (resume) => navigate(`/resume/${resume.id}/preview`)

  const handleDownload = async (resume) => {
    try {
      await resumeService.download(resume.id, `${resume.resume_name}.${resume.file_type}`)
    } catch (err) {
      toast.error(err.message || "Failed to download resume.")
    }
  }

  const handleSetActive = async (resume) => {
    try {
      await setActive(resume.id)
      toast.success(`"${resume.resume_name}" is now your active resume.`)
    } catch (err) {
      toast.error(err.message || "Failed to set active resume.")
    }
  }

  const handleConfirmDelete = async () => {
    const target = deleteTarget
    setDeleteTarget(null)
    try {
      await remove(target.id)
      toast.success("Resume deleted.")
    } catch (err) {
      toast.error(err.message || "Failed to delete resume.")
    }
  }

  const handleReplaced = () => {
    setReplaceTarget(null)
    refresh()
  }

  const hasSearch = search.trim().length > 0
  const showEmpty = !loading && !error && resumes.length === 0

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="My Resumes"
        description="Upload, preview, and manage all your resumes in one place."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Resume" }]}
      >
        <Button onClick={() => navigate("/resume/upload")} size="sm" className="cursor-pointer">
          <UploadCloud className="h-3.5 w-3.5" /> Upload Resume
        </Button>
      </PageHeader>

      {/* Search */}
      <div className="relative max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground/60" />
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by name or file type…"
          className="pl-9"
          aria-label="Search resumes"
        />
      </div>

      {/* States */}
      {error ? (
        <ErrorState
          title="Couldn't load your resumes"
          message={error}
          onRetry={refresh}
        />
      ) : loading ? (
        <ResumeListSkeleton />
      ) : showEmpty ? (
        hasSearch ? (
          <EmptyState
            title="No matching resumes"
            description={`No resumes match "${search}". Try a different search term.`}
            type="resume"
          />
        ) : (
          <EmptyState
            title="No Resumes Uploaded Yet"
            description="Upload your first resume in PDF or DOCX format to get started."
            type="resume"
            actionText="Upload Resume"
            onAction={() => navigate("/resume/upload")}
          />
        )
      ) : (
        <>
          <p className="text-xs text-muted-foreground">
            {total} {total === 1 ? "resume" : "resumes"}
          </p>

          {/* Desktop: table */}
          <div className="hidden md:block">
            <ResumeListTable
              resumes={resumes}
              onOpen={handleOpen}
              onPreview={handlePreview}
              onDownload={handleDownload}
              onRename={setRenameTarget}
              onReplace={setReplaceTarget}
              onSetActive={handleSetActive}
              onDelete={setDeleteTarget}
            />
          </div>

          {/* Mobile: stacked cards */}
          <div className="grid gap-3 md:hidden">
            {resumes.map((resume) => (
              <ResumeCard
                key={resume.id}
                resume={resume}
                onOpen={handleOpen}
                onPreview={handlePreview}
                onDownload={handleDownload}
                onRename={setRenameTarget}
                onReplace={setReplaceTarget}
                onSetActive={handleSetActive}
                onDelete={setDeleteTarget}
              />
            ))}
          </div>
        </>
      )}

      {/* Dialogs */}
      <RenameResumeDialog
        open={!!renameTarget}
        onOpenChange={(open) => !open && setRenameTarget(null)}
        resume={renameTarget}
        onRename={rename}
      />

      <DeleteConfirmationDialog
        open={!!deleteTarget}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        resume={deleteTarget}
        onConfirm={handleConfirmDelete}
      />

      <Dialog open={!!replaceTarget} onOpenChange={(open) => !open && setReplaceTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-primary" /> Replace resume file
            </DialogTitle>
            <DialogDescription>
              Upload a new file for "{replaceTarget?.resume_name}". The name and active status stay the same.
            </DialogDescription>
          </DialogHeader>
          {replaceTarget && (
            <ResumeUploadCard resumeId={replaceTarget.id} onUploaded={handleReplaced} />
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

function ResumeListSkeleton() {
  return (
    <div className="rounded-lg border border-border bg-card divide-y divide-border/40">
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 p-4">
          <Skeleton className="h-10 w-10 rounded-lg" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-3.5 w-1/3" />
            <Skeleton className="h-3 w-1/5" />
          </div>
          <Skeleton className="h-6 w-16 rounded-full" />
          <Skeleton className="h-8 w-8 rounded-md" />
        </div>
      ))}
    </div>
  )
}

export default Resume
