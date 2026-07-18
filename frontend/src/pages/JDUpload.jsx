import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { ArrowLeft, CheckCircle2 } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card"
import { Button } from "@/components/ui/Button"
import JDUploadCard from "@/components/jd/JDUploadCard"

export const JDUpload = () => {
  const navigate = useNavigate()
  const [added, setAdded] = useState([])

  const handleUploaded = (jd) => {
    setAdded((prev) => [jd, ...prev])
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Add Job Descriptions"
        description="Paste or upload job descriptions to compare against your active resume."
        items={[
          { label: "Dashboard", path: "/dashboard" },
          { label: "JD Matching", path: "/jd-matching" },
          { label: "Add JD" },
        ]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/jd-matching")} className="cursor-pointer">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Results
        </Button>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">New Job Description</CardTitle>
            <CardDescription>
              Add as many as you like — you can match them all against your active resume at once.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <JDUploadCard onUploaded={handleUploaded} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Added This Session</CardTitle>
            <CardDescription>{added.length} job description(s) added.</CardDescription>
          </CardHeader>
          <CardContent>
            {added.length === 0 ? (
              <p className="text-xs text-muted-foreground/70">Nothing added yet.</p>
            ) : (
              <ul className="space-y-2">
                {added.map((jd) => (
                  <li key={jd.id} className="flex items-start gap-2 rounded-md border border-success/15 bg-success/5 p-2.5">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-success" />
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-foreground">{jd.job_title}</p>
                      <p className="truncate text-[11px] text-muted-foreground/70">{jd.company_name}</p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
            {added.length > 0 && (
              <Button className="mt-4 w-full cursor-pointer" onClick={() => navigate("/jd-matching")}>
                View Match Results
              </Button>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

export default JDUpload
