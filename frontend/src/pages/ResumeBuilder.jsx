import PageHeader from "../components/common/PageHeader"
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../components/ui/Card"
import { Button } from "../components/ui/Button"
import { toast } from "../components/ui/Toast"

export const ResumeBuilder = () => {
  const handleCreate = () => {
    toast.success("AI resume generation steps will be loaded in Stage 7.")
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Resume Builder"
        description="Build ATS-friendly, professional resumes with the help of AI templates."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Resume Builder" }]}
      />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card className="flex flex-col justify-between">
          <CardHeader>
            <CardTitle className="text-sm">Modern Tech Template</CardTitle>
            <CardDescription>Minimalist layout tailored for software engineering roles.</CardDescription>
          </CardHeader>
          <CardContent className="pt-0">
            <Button onClick={handleCreate} className="w-full font-medium cursor-pointer">
              Use Template
            </Button>
          </CardContent>
        </Card>
        <Card className="flex flex-col justify-between">
          <CardHeader>
            <CardTitle className="text-sm">Executive Leadership Template</CardTitle>
            <CardDescription>Structured template optimized for management roles.</CardDescription>
          </CardHeader>
          <CardContent className="pt-0">
            <Button onClick={handleCreate} className="w-full font-medium cursor-pointer">
              Use Template
            </Button>
          </CardContent>
        </Card>
        <Card className="flex flex-col justify-between">
          <CardHeader>
            <CardTitle className="text-sm">Creative Design Template</CardTitle>
            <CardDescription>Modern style layout for designers and product managers.</CardDescription>
          </CardHeader>
          <CardContent className="pt-0">
            <Button onClick={handleCreate} className="w-full font-medium cursor-pointer">
              Use Template
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
export default ResumeBuilder
