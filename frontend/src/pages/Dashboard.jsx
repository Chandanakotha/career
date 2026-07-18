// Stage 13 — Career SaaS Dashboard.
// Fetches the full aggregated overview in a single call and distributes it to
// prop-driven section components. Read-only; every figure comes from existing
// modules via /api/dashboard.
import { useEffect, useRef, useState } from "react"
import { useAuth } from "@/context/AuthContext"
import { dashboardService } from "@/services/dashboardService"
import { Skeleton } from "@/components/ui/Skeleton"
import ErrorState from "@/components/common/ErrorState"
import WelcomeHeader from "@/components/dashboard/WelcomeHeader"
import QuickActions from "@/components/dashboard/QuickActions"
import StatisticsCards from "@/components/dashboard/StatisticsCards"
import ATSOverviewCard from "@/components/dashboard/ATSOverviewCard"
import JobMatchingOverviewCard from "@/components/dashboard/JobMatchingOverviewCard"
import ApplicationsOverviewCard from "@/components/dashboard/ApplicationsOverviewCard"
import ColdEmailOverviewCard from "@/components/dashboard/ColdEmailOverviewCard"
import DashboardCharts from "@/components/dashboard/DashboardCharts"
import RecentActivityCard from "@/components/dashboard/RecentActivityCard"
import NotificationsCard from "@/components/dashboard/NotificationsCard"
import TipsCard from "@/components/dashboard/TipsCard"
import RecentItemsCard from "@/components/dashboard/RecentItemsCard"

function DashboardSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-20 w-full" />
      <Skeleton className="h-32 w-full" />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-5">
        {Array.from({ length: 10 }).map((_, i) => <Skeleton key={i} className="h-20 w-full" />)}
      </div>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Skeleton className="h-72 w-full lg:col-span-2" />
        <Skeleton className="h-72 w-full" />
      </div>
    </div>
  )
}

export const Dashboard = () => {
  const { user } = useAuth()
  const [state, setState] = useState({ status: "loading", data: null })
  // Bumping this ref triggers a re-fetch (used by the retry button).
  const [reloadKey, setReloadKey] = useState(0)
  const requestRef = useRef(0)

  useEffect(() => {
    const requestId = ++requestRef.current
    let cancelled = false
    const run = async () => {
      try {
        const data = await dashboardService.overview()
        if (!cancelled && requestId === requestRef.current) setState({ status: "ready", data })
      } catch {
        if (!cancelled && requestId === requestRef.current) setState({ status: "error", data: null })
      }
    }
    run()
    return () => { cancelled = true }
  }, [reloadKey])

  const retry = () => {
    setState({ status: "loading", data: null })
    setReloadKey((k) => k + 1)
  }

  if (state.status === "loading") return <DashboardSkeleton />
  if (state.status === "error") {
    return (
      <ErrorState
        title="Couldn't load your dashboard"
        message="We couldn't fetch your dashboard data. Please try again."
        onRetry={retry}
      />
    )
  }

  const d = state.data || {}

  return (
    <div className="space-y-6">
      {/* Welcome header + global search */}
      <WelcomeHeader user={d.user || user} />

      {/* Quick actions */}
      <QuickActions />

      {/* Statistics cards */}
      <StatisticsCards stats={d.stats} />

      {/* Module overviews */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <ApplicationsOverviewCard applications={d.applications} />
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            <JobMatchingOverviewCard jobs={d.jobs} />
            <ColdEmailOverviewCard email={d.email} />
          </div>
        </div>
        <div className="space-y-6">
          <ATSOverviewCard ats={d.ats} />
          <RecentItemsCard recentItems={d.recent_items} />
        </div>
      </div>

      {/* Charts */}
      <DashboardCharts charts={d.charts} />

      {/* Activity + notifications + tips */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <RecentActivityCard activity={d.activity} />
        <NotificationsCard notifications={d.notifications} />
        <TipsCard tips={d.tips} />
      </div>
    </div>
  )
}

export default Dashboard
