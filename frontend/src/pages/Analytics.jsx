// Stage 14 — Career SaaS Analytics.
// Fetches the full analytics payload in a single call and distributes it to
// prop-driven sections. Read-only: every figure, insight and recommendation is
// computed by /api/analytics from data the other modules already own.
//
// Two fetches, deliberately: changing a *filter* refetches the whole payload
// (filters update every section), while changing the trend *period* refetches
// only /analytics/trends, so the rest of the page doesn't churn.
import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react"
import { SlidersHorizontal, RefreshCw, X } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import ErrorState from "@/components/common/ErrorState"
import EmptyState from "@/components/common/EmptyState"
import { Button } from "@/components/ui/Button"
import { Badge } from "@/components/ui/Badge"
import { Skeleton } from "@/components/ui/Skeleton"
import { toast } from "@/components/ui/Toast"
import { analyticsService } from "@/services/analyticsService"
import { ANALYTICS_DEFAULT_PERIOD } from "@/constants/api"
import AnalyticsSkeleton from "@/components/analytics/AnalyticsSkeleton"
import FilterDrawer from "@/components/analytics/FilterDrawer"
import { EMPTY_FILTERS, countActiveFilters } from "@/lib/analyticsFilters"
import ExportDialog from "@/components/analytics/ExportDialog"
import InsightsSection from "@/components/analytics/InsightsSection"
import ComparisonView from "@/components/analytics/ComparisonView"

// Charts are the heaviest part of the page and sit below the fold — load them
// only once the payload is in hand.
const PerformanceSection = lazy(() => import("@/components/analytics/PerformanceSection"))
const ATSAnalyticsSection = lazy(() => import("@/components/analytics/ATSAnalyticsSection"))
const JobMatchAnalyticsSection = lazy(() => import("@/components/analytics/JobMatchAnalyticsSection"))
const ApplicationAnalyticsSection = lazy(() => import("@/components/analytics/ApplicationAnalyticsSection"))
const EmailAnalyticsSection = lazy(() => import("@/components/analytics/EmailAnalyticsSection"))
const TrendsSection = lazy(() => import("@/components/analytics/TrendsSection"))

const ChartFallback = ({ height = "h-64" }) => <Skeleton className={`${height} w-full`} />

export const Analytics = () => {
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [period, setPeriod] = useState(ANALYTICS_DEFAULT_PERIOD)
  const [state, setState] = useState({ status: "loading", data: null, error: null })
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [trendsBusy, setTrendsBusy] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  // The period the payload was fetched with. Kept in a ref so a filter change
  // refetches at the period the user is actually looking at, without making the
  // overview effect re-run whenever the period changes.
  const periodRef = useRef(ANALYTICS_DEFAULT_PERIOD)
  const lastFetchedPeriod = useRef(ANALYTICS_DEFAULT_PERIOD)
  const overviewRequest = useRef(0)
  const trendsRequest = useRef(0)

  // Full payload — on mount, on filter change, and on retry.
  useEffect(() => {
    const requestId = ++overviewRequest.current
    let cancelled = false
    const run = async () => {
      try {
        const data = await analyticsService.overview(filters, periodRef.current)
        if (!cancelled && requestId === overviewRequest.current) {
          lastFetchedPeriod.current = periodRef.current
          setState({ status: "ready", data, error: null })
        }
      } catch (err) {
        if (!cancelled && requestId === overviewRequest.current) {
          setState({ status: "error", data: null, error: err?.message })
        }
      }
    }
    run()
    return () => { cancelled = true }
  }, [filters, reloadKey])

  // Trends only — when the user switches period. Returns early when this effect
  // fires for a filter change, because the overview already returned trends.
  useEffect(() => {
    if (period === lastFetchedPeriod.current) return undefined
    const requestId = ++trendsRequest.current
    let cancelled = false
    const run = async () => {
      try {
        const result = await analyticsService.trends(filters, period)
        if (!cancelled && requestId === trendsRequest.current) {
          lastFetchedPeriod.current = period
          setState((s) => (s.data ? { ...s, data: { ...s.data, trends: result.trends } } : s))
        }
      } catch {
        if (!cancelled && requestId === trendsRequest.current) {
          toast.error("Couldn't load trends for that period. Please try again.")
        }
      } finally {
        if (!cancelled && requestId === trendsRequest.current) setTrendsBusy(false)
      }
    }
    run()
    return () => { cancelled = true }
  }, [period, filters])

  const handlePeriodChange = useCallback((next) => {
    setPeriod((current) => {
      if (next === current) return current
      periodRef.current = next
      return next
    })
    setTrendsBusy(true)
  }, [])

  const handleApply = useCallback((next) => setFilters(next), [])
  const handleReset = useCallback(() => setFilters(EMPTY_FILTERS), [])

  const retry = useCallback(() => {
    setState({ status: "loading", data: null, error: null })
    setReloadKey((k) => k + 1)
  }, [])

  const activeCount = countActiveFilters(filters)

  const header = (
    <PageHeader
      title="Analytics & Metrics"
      description="Understand your job search with insights drawn from your ATS scores, matches, applications and outreach."
      items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Analytics" }]}
    >
      <Button variant="outline" size="sm" onClick={() => setDrawerOpen(true)} className="cursor-pointer">
        <SlidersHorizontal className="mr-1.5 h-3.5 w-3.5" />
        Filters
        {activeCount > 0 && (
          <Badge variant="secondary" className="ml-1.5 px-1.5 py-0 text-[10px]">{activeCount}</Badge>
        )}
      </Button>
      <ExportDialog filters={filters} disabled={state.status !== "ready"} />
    </PageHeader>
  )

  if (state.status === "loading") {
    return (
      <div className="space-y-6 animate-fade-in">
        {header}
        <AnalyticsSkeleton />
      </div>
    )
  }

  if (state.status === "error") {
    return (
      <div className="space-y-6 animate-fade-in">
        {header}
        <ErrorState
          title="Couldn't load your analytics"
          message={state.error || "We couldn't fetch your analytics data. Please try again."}
          onRetry={retry}
        />
      </div>
    )
  }

  const d = state.data || {}
  // Nothing anywhere — show one honest empty state instead of five stacked ones.
  const hasAnyData = Boolean(
    d.ats?.has_data || d.jobs?.has_data || d.applications?.has_data || d.emails?.has_data
  )

  return (
    <div className="space-y-8 animate-fade-in">
      {header}

      {activeCount > 0 && (
        <div className="flex items-center gap-2 rounded-lg border border-primary/25 bg-primary/5 px-3 py-2">
          <SlidersHorizontal className="h-3.5 w-3.5 shrink-0 text-primary" />
          <span className="text-[11px] text-muted-foreground/85">
            {activeCount} filter{activeCount === 1 ? "" : "s"} applied to every section below.
          </span>
          <Button variant="ghost" size="sm" onClick={handleReset} className="ml-auto h-7 px-2 text-[11px] cursor-pointer">
            <X className="mr-1 h-3 w-3" />
            Clear
          </Button>
        </div>
      )}

      {!hasAnyData ? (
        <EmptyState
          title="No analytics yet"
          description={
            activeCount > 0
              ? "No data matches these filters. Try widening the date range or clearing them."
              : "Run an ATS check, match a job description, track an application or send a campaign — your analytics build from there."
          }
          actionText={activeCount > 0 ? "Clear filters" : undefined}
          onAction={activeCount > 0 ? handleReset : undefined}
        />
      ) : (
        <>
          <Suspense fallback={<ChartFallback height="h-48" />}>
            <PerformanceSection performance={d.performance} />
          </Suspense>

          <Suspense fallback={<ChartFallback />}>
            <ATSAnalyticsSection ats={d.ats} />
          </Suspense>

          <Suspense fallback={<ChartFallback />}>
            <JobMatchAnalyticsSection jobs={d.jobs} />
          </Suspense>

          <Suspense fallback={<ChartFallback />}>
            <ApplicationAnalyticsSection applications={d.applications} />
          </Suspense>

          <Suspense fallback={<ChartFallback />}>
            <EmailAnalyticsSection emails={d.emails} />
          </Suspense>

          <Suspense fallback={<ChartFallback height="h-72" />}>
            <TrendsSection
              trends={d.trends}
              period={period}
              onPeriodChange={handlePeriodChange}
              loading={trendsBusy}
            />
          </Suspense>

          <ComparisonView comparison={d.comparison} />

          <InsightsSection insights={d.insights || []} recommendations={d.recommendations || []} />
        </>
      )}

      <div className="flex items-center justify-between border-t border-border/40 pt-4">
        <span className="text-[10px] text-muted-foreground/60">
          {d.generated_at ? `Generated ${new Date(d.generated_at).toLocaleString()}` : ""}
        </span>
        <Button variant="ghost" size="sm" onClick={retry} className="h-7 px-2 text-[11px] cursor-pointer">
          <RefreshCw className="mr-1 h-3 w-3" />
          Refresh
        </Button>
      </div>

      <FilterDrawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        filters={filters}
        onApply={handleApply}
        onReset={handleReset}
      />
    </div>
  )
}

export default Analytics
