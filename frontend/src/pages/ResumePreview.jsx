import { useParams, useNavigate } from "react-router-dom"
import { ArrowLeft, Download } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Skeleton } from "@/components/ui/Skeleton"
import { toast } from "@/components/ui/Toast"
import { resumeService } from "@/services/resumeService"
import { useResumeResource } from "@/hooks/useResume"
import FilePreview from "@/components/resume/FilePreview"

export const ResumePreview = () => {
  const { id } = useParams()
  const navigate = useNavigate()

  const { resume, loading, error, retry } = useResumeResource(id)

  const handleDownload = async (target) => {
    const r = target || resume
    try {
      await resumeService.download(r.id, `${r.resume_name}.${r.file_type}`)
    } catch (err) {
      toast.error(err.message || "Failed to download resume.")
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title={resume ? resume.resume_name : "Resume Preview"}
        description="Preview your resume in the browser."
        items={[
          { label: "Dashboard", path: "/dashboard" },
          { label: "Resume", path: "/resume" },
          { label: "Preview" },
        ]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/resume")} className="cursor-pointer">
          <ArrowLeft className="h-3.5 w-3.5" /> Back
        </Button>
        {resume && (
          <Button size="sm" onClick={() => handleDownload()} className="cursor-pointer">
            <Download className="h-3.5 w-3.5" /> Download
          </Button>
        )}
      </PageHeader>

      {error ? (
        <ErrorState title="Resume not found" message={error} onRetry={retry} />
      ) : loading ? (
        <Skeleton className="h-[75vh] w-full rounded-lg" />
      ) : resume ? (
        <FilePreview key={resume.id} resume={resume} onDownload={handleDownload} />
      ) : null}
    </div>
  )
}

export default ResumePreview
