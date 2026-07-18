import { useNavigate } from "react-router-dom"
import { ArrowLeft, FileText, ShieldCheck, HardDrive } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import { Button } from "@/components/ui/Button"
import { Card, CardContent } from "@/components/ui/Card"
import ResumeUploadCard from "@/components/resume/ResumeUploadCard"

const guidelines = [
  { icon: FileText, text: "Accepted formats: PDF (.pdf) and Word (.docx)" },
  { icon: HardDrive, text: "Maximum file size: 10 MB" },
  { icon: ShieldCheck, text: "Your first resume is set active automatically" },
]

export const ResumeUpload = () => {
  const navigate = useNavigate()

  const handleUploaded = (resume) => {
    // Go to the new resume's details page.
    if (resume?.id) navigate(`/resume/${resume.id}`)
    else navigate("/resume")
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Upload Resume"
        description="Add a new resume to your library. You can preview, rename, and manage it afterwards."
        items={[
          { label: "Dashboard", path: "/dashboard" },
          { label: "Resume", path: "/resume" },
          { label: "Upload" },
        ]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/resume")} className="cursor-pointer">
          <ArrowLeft className="h-3.5 w-3.5" /> Back
        </Button>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <Card>
            <CardContent className="pt-6">
              <ResumeUploadCard onUploaded={handleUploaded} />
            </CardContent>
          </Card>
        </div>

        <Card className="h-fit">
          <CardContent className="pt-6">
            <h3 className="text-sm font-semibold text-foreground mb-4">Guidelines</h3>
            <ul className="space-y-3">
              {guidelines.map(({ icon: Icon, text }, i) => (
                <li key={i} className="flex items-start gap-3 text-xs text-secondary-foreground">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <Icon className="h-3.5 w-3.5" />
                  </span>
                  <span className="leading-relaxed pt-1">{text}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

export default ResumeUpload
