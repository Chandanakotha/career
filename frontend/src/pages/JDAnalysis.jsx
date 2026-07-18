import { useParams, useNavigate } from "react-router-dom"
import { ArrowLeft, Building2, CalendarClock, AlertTriangle, FileText } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import ErrorState from "@/components/common/ErrorState"
import { Card, CardContent } from "@/components/ui/Card"
import { Skeleton } from "@/components/ui/Skeleton"
import { Button } from "@/components/ui/Button"
import { formatDateTime } from "@/lib/helpers"
import { useJDAnalysis } from "@/hooks/useJDAnalysis"
import CircularScore from "@/components/ats/CircularScore"
import RecommendationBadge from "@/components/jd/RecommendationBadge"
import ApplyButton from "@/components/jd/ApplyButton"
import {
  WhyScoreCard, StrengthCard, MissingRequirementsCard, PreparationCard,
  ResumeImprovementCard, KeywordComparisonCard, JDSummaryCard, DecisionSummaryCard,
  FactorBreakdownCard,
} from "@/components/jd/AnalysisSections"

export const JDAnalysis = () => {
  const { id } = useParams()
  const navigate = useNavigate()
  const { analysis, loading, error, applying, toggleApplied } = useJDAnalysis(id)

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="JD Analysis"
        description="Evidence-based analysis of this job description against your active resume."
        items={[
          { label: "Dashboard", path: "/dashboard" },
          { label: "JD Matching", path: "/jd-matching" },
          { label: "Analysis" },
        ]}
      >
        <Button variant="outline" size="sm" onClick={() => navigate("/jd-matching")} className="cursor-pointer">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Results
        </Button>
      </PageHeader>

      {error ? (
        <ErrorState title="Couldn't load analysis" message={error} onRetry={() => window.location.reload()} />
      ) : loading || !analysis ? (
        <AnalysisSkeleton />
      ) : (
        <>
          {/* Header: company, title, score, recommendation, date, apply */}
          <Card>
            <CardContent className="flex flex-col gap-5 p-6 sm:flex-row sm:items-center">
              <CircularScore
                report={{ score: analysis.match_score, grade_color: analysis.recommendation_color }}
                size={120}
                stroke={10}
              />
              <div className="flex-1">
                <div className="mb-1 flex items-center gap-2 text-xs text-muted-foreground/70">
                  <Building2 className="h-3.5 w-3.5" /> {analysis.company_name}
                </div>
                <h2 className="text-lg font-bold text-foreground">{analysis.job_title}</h2>
                <div className="mt-2 flex flex-wrap items-center gap-3">
                  <RecommendationBadge match={{ match_score: analysis.match_score, recommendation: analysis.recommendation }} />
                  <span className="flex items-center gap-1 text-[11px] text-muted-foreground/60">
                    <CalendarClock className="h-3 w-3" />
                    Analyzed {formatDateTime(analysis.last_analyzed_at)}
                  </span>
                  <span className="flex items-center gap-1 text-[11px] text-muted-foreground/60">
                    <FileText className="h-3 w-3" /> {analysis.resume_name}
                  </span>
                </div>
              </div>
              <ApplyButton applied={analysis.applied} applying={applying} onToggle={toggleApplied} />
            </CardContent>
          </Card>

          {!analysis.assessable && (
            <div className="flex items-center gap-2 rounded-lg border border-warning/30 bg-warning/10 p-3 text-xs text-warning">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              This job description doesn't contain enough explicit requirements for a full analysis.
            </div>
          )}

          {/* Decision first, then evidence sections */}
          <DecisionSummaryCard decision={analysis.decision} />

          <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
            <div className="space-y-6">
              <WhyScoreCard bullets={analysis.why_score} />
              <StrengthCard strengths={analysis.strengths} />
              <MissingRequirementsCard missing={analysis.missing} />
              <KeywordComparisonCard keywords={analysis.keywords} />
              <PreparationCard items={analysis.preparation} />
              <ResumeImprovementCard items={analysis.resume_improvements} />
            </div>
            <div className="space-y-6">
              <FactorBreakdownCard breakdown={analysis.breakdown} />
              <JDSummaryCard summary={analysis.jd_summary} />
            </div>
          </div>
        </>
      )}
    </div>
  )
}

function AnalysisSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-32 rounded-lg" />
      <Skeleton className="h-20 rounded-lg" />
      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-6">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-28 rounded-lg" />)}
        </div>
        <Skeleton className="h-64 rounded-lg" />
      </div>
    </div>
  )
}

export default JDAnalysis
