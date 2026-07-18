import { useState, useMemo } from "react"
import { useNavigate } from "react-router-dom"
import {
  ShieldCheck, ScanLine, FileText, Loader2, Star, Download, Printer,
} from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import EmptyState from "@/components/common/EmptyState"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Card, CardContent } from "@/components/ui/Card"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/Select"
import { toast } from "@/components/ui/Toast"
import { useResumeList } from "@/hooks/useResume"
import { useATSResults } from "@/hooks/useATS"
import { atsService } from "@/services/atsService"
import ScoreSummaryCard from "@/components/ats/ScoreSummaryCard"
import ScoreBreakdown from "@/components/ats/ScoreBreakdown"
import CriticalIssues from "@/components/ats/CriticalIssues"
import Recommendations from "@/components/ats/Recommendations"
import Strengths from "@/components/ats/Strengths"
import ReportHistory from "@/components/ats/ReportHistory"
import ATSCheckItem from "@/components/ats/ATSCheckItem"

export const ATSChecker = () => {
  const navigate = useNavigate()
  const {
    resumes, activeResumeId, loading: resumesLoading, error: resumesError, refresh,
  } = useResumeList()

  const [chosenId, setChosenId] = useState(null)
  const selectedId =
    chosenId ??
    (activeResumeId != null
      ? String(activeResumeId)
      : resumes.length > 0
        ? String(resumes[0].id)
        : null)
  const resumeId = selectedId ? Number(selectedId) : null

  const { report, history, loading, generating, error, generate, viewReport } =
    useATSResults(resumeId)

  // Only show the report if it belongs to the selected resume.
  const currentReport = report && report.resume_id === resumeId ? report : null

  const selectedResume = useMemo(
    () => resumes.find((r) => String(r.id) === selectedId),
    [resumes, selectedId]
  )

  const [downloading, setDownloading] = useState(false)

  const handleGenerate = async (force = false) => {
    try {
      await generate({ force })
      toast.success("ATS report generated.")
    } catch (err) {
      toast.error(err.message || "Failed to generate the ATS report.")
    }
  }

  const handleDownload = async () => {
    if (!currentReport?.report_id) return
    setDownloading(true)
    try {
      await atsService.downloadPdf({
        reportId: currentReport.report_id,
        filename: `ATS Report - ${currentReport.resume_name}.pdf`,
      })
    } catch (err) {
      toast.error(err.message || "Failed to download the PDF.")
    } finally {
      setDownloading(false)
    }
  }

  const handleSelectHistory = async (reportId) => {
    try {
      await viewReport(reportId)
    } catch (err) {
      toast.error(err.message || "Failed to load that report.")
    }
  }

  const hasNoResumes = !resumesLoading && !resumesError && resumes.length === 0

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="ATS Score & Report"
        description="Generate a detailed ATS compatibility score and report for your resume."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "ATS Score" }]}
      />

      {resumesError ? (
        <ErrorState title="Couldn't load your resumes" message={resumesError} onRetry={refresh} />
      ) : hasNoResumes ? (
        <EmptyState
          title="No Resumes to Score"
          description="Upload a resume in PDF or DOCX format to generate an ATS report."
          type="resume"
          actionText="Upload Resume"
          onAction={() => navigate("/resume/upload")}
        />
      ) : (
        <>
          {/* Controls */}
          <Card className="no-print">
            <CardContent className="flex flex-col gap-4 p-4 lg:flex-row lg:items-end">
              <div className="flex-1">
                <label className="mb-1.5 block text-xs font-semibold text-muted-foreground/80">
                  Select Resume
                </label>
                {resumesLoading ? (
                  <Skeleton className="h-10 w-full rounded-lg" />
                ) : (
                  <Select value={selectedId ?? ""} onValueChange={setChosenId}>
                    <SelectTrigger>
                      <SelectValue placeholder="Choose a resume" />
                    </SelectTrigger>
                    <SelectContent>
                      {resumes.map((r) => (
                        <SelectItem key={r.id} value={String(r.id)}>
                          <span className="flex items-center gap-2">
                            <FileText className="h-3.5 w-3.5 text-muted-foreground" />
                            {r.resume_name}
                            <span className="text-[10px] uppercase text-muted-foreground/60">
                              {r.file_type}
                            </span>
                            {r.id === activeResumeId && (
                              <Star className="h-3 w-3 fill-primary text-primary" />
                            )}
                          </span>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {currentReport && (
                  <>
                    <Button variant="outline" onClick={handleDownload} disabled={downloading} className="cursor-pointer">
                      {downloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
                      Download PDF
                    </Button>
                    <Button variant="outline" onClick={() => window.print()} className="cursor-pointer">
                      <Printer className="h-4 w-4" /> Print
                    </Button>
                  </>
                )}
                <Button onClick={() => handleGenerate(!!currentReport)} disabled={!resumeId || generating} className="cursor-pointer">
                  {generating ? (
                    <><Loader2 className="h-4 w-4 animate-spin" /> Generating…</>
                  ) : (
                    <><ScanLine className="h-4 w-4" /> {currentReport ? "Regenerate" : "Generate Report"}</>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Results */}
          {error ? (
            <ErrorState title="Report failed" message={error} onRetry={() => handleGenerate(true)} />
          ) : generating || (loading && !currentReport) ? (
            <ResultsSkeleton />
          ) : currentReport ? (
            <ResultsView
              report={currentReport}
              history={history}
              onSelectHistory={handleSelectHistory}
            />
          ) : (
            <IdlePrompt
              resumeName={selectedResume?.resume_name}
              onGenerate={() => handleGenerate(false)}
              disabled={!resumeId}
            />
          )}
        </>
      )}
    </div>
  )
}

function ResultsView({ report, history, onSelectHistory }) {
  const warnings = report.warnings || []
  const passed = report.passed_checks || []

  return (
    <div className="ats-print-area space-y-6">
      <ScoreSummaryCard report={report} />

      <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
        <div className="space-y-6 order-2 lg:order-1">
          <ScoreBreakdown breakdown={report.breakdown} />
          <CriticalIssues issues={report.critical_issues} />
          <Recommendations recommendations={report.recommendations} />
          <Strengths strengths={report.strengths} />

          {warnings.length > 0 && (
            <DetailSection title="Warnings" items={warnings} />
          )}
          {passed.length > 0 && (
            <DetailSection title="Passed Checks" items={passed} />
          )}
        </div>

        <div className="order-1 space-y-6 lg:order-2 no-print">
          <ReportHistory
            history={history}
            currentReportId={report.report_id}
            onSelect={onSelectHistory}
          />
        </div>
      </div>
    </div>
  )
}

function DetailSection({ title, items }) {
  return (
    <div>
      <h3 className="mb-2.5 text-sm font-bold tracking-tight text-foreground">
        {title}
        <span className="ml-2 text-xs font-normal text-muted-foreground/60">{items.length}</span>
      </h3>
      <div className="space-y-2">
        {items.map((c) => (
          <ATSCheckItem key={c.id} check={c} />
        ))}
      </div>
    </div>
  )
}

function IdlePrompt({ resumeName, onGenerate, disabled }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border bg-card/30 p-10 text-center animate-fade-in">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl border border-border/50 bg-secondary text-primary">
        <ShieldCheck className="h-5 w-5" />
      </div>
      <h3 className="mb-1.5 text-sm font-bold text-foreground">Generate your ATS report</h3>
      <p className="mb-5 max-w-xs text-xs leading-relaxed text-muted-foreground/80">
        {resumeName
          ? `Score "${resumeName}" for ATS compatibility and get a detailed, actionable report.`
          : "Select a resume and generate a report to see your ATS compatibility score."}
      </p>
      <Button onClick={onGenerate} disabled={disabled} size="sm" className="cursor-pointer">
        <ScanLine className="h-3.5 w-3.5" /> Generate Report
      </Button>
    </div>
  )
}

function ResultsSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-40 rounded-lg" />
      <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 rounded-lg" />
          ))}
        </div>
        <Skeleton className="h-48 rounded-lg" />
      </div>
    </div>
  )
}

export default ATSChecker
