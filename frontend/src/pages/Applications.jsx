import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { Search } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import EmptyState from "@/components/common/EmptyState"
import ErrorState from "@/components/common/ErrorState"
import { Input } from "@/components/ui/Input"
import { Button } from "@/components/ui/Button"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Pagination, PaginationContent, PaginationItem, PaginationPrevious, PaginationNext,
} from "@/components/ui/Pagination"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { useApplications } from "@/hooks/useApplications"
import { applicationService } from "@/services/applicationService"
import ApplicationSummaryCards from "@/components/application/ApplicationSummaryCards"
import ApplicationFilterPanel from "@/components/application/ApplicationFilterPanel"
import ApplicationTable from "@/components/application/ApplicationTable"
import ApplicationCard from "@/components/application/ApplicationCard"
import ApplicationDetailsDialog from "@/components/application/ApplicationDetailsDialog"

export const Applications = () => {
  const navigate = useNavigate()
  const {
    applications, summary, total, totalPages, loading, error,
    search, status, dateFrom, dateTo, sort, page,
    setSearch, setStatus, setDateFrom, setDateTo, setSort, setPage, refresh,
  } = useApplications()

  const [detailsTarget, setDetailsTarget] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const handleStatusChange = async (id, newStatus) => {
    try {
      await applicationService.updateStatus(id, newStatus)
      toast.success(`Status updated to "${newStatus}".`)
      await refresh()
      setDetailsTarget((prev) => (prev && prev.id === id ? { ...prev, status: newStatus } : prev))
    } catch (err) {
      toast.error(err.message || "Failed to update status.")
    }
  }

  const handleUpdate = async (id, fields) => {
    try {
      const updated = await applicationService.update(id, fields)
      toast.success("Application updated.")
      await refresh()
      setDetailsTarget((prev) => (prev && prev.id === id ? updated : prev))
      return updated
    } catch (err) {
      toast.error(err.message || "Failed to update application.")
      throw err
    }
  }

  const handleCopyLink = async (link) => {
    try {
      await navigator.clipboard.writeText(link)
      toast.success("Job link copied.")
    } catch {
      toast.error("Couldn't copy the link.")
    }
  }

  const handleConfirmDelete = async () => {
    const target = deleteTarget
    setDeleteTarget(null)
    try {
      await applicationService.remove(target.id)
      toast.success("Application deleted.")
      await refresh()
    } catch (err) {
      toast.error(err.message || "Failed to delete application.")
    }
  }

  const goAnalyze = (jdId) => navigate(`/jd-matching/${jdId}`)

  const isFiltering = search.trim() || status !== "All" || dateFrom || dateTo
  const showEmpty = !loading && !error && total === 0 && !isFiltering

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Application Tracker"
        description="Track, update, and manage every job application in one place."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "Applications" }]}
      />

      <ApplicationSummaryCards summary={summary} />

      {error ? (
        <ErrorState title="Couldn't load applications" message={error} onRetry={refresh} />
      ) : showEmpty ? (
        <EmptyState
          title="No Applications Yet"
          description="Mark a job as applied from a JD analysis and it will show up here automatically."
          type="applications"
          actionText="Find Jobs to Match"
          onAction={() => navigate("/jd-matching")}
        />
      ) : (
        <>
          <div className="space-y-3">
            <div className="relative max-w-sm">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground/60" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search company, title, status or date…"
                className="pl-9"
                aria-label="Search applications"
              />
            </div>
            <ApplicationFilterPanel
              status={status} onStatusChange={setStatus}
              sort={sort} onSortChange={setSort}
              dateFrom={dateFrom} dateTo={dateTo}
              onDateFrom={setDateFrom} onDateTo={setDateTo}
            />
          </div>

          {loading ? (
            <TableSkeleton />
          ) : applications.length === 0 ? (
            <EmptyState title="No Matching Applications" description="No applications match your search or filters." type="applications" />
          ) : (
            <>
              <p className="text-xs text-muted-foreground">{total} application{total === 1 ? "" : "s"}</p>

              <div className="hidden md:block">
                <ApplicationTable
                  applications={applications}
                  onStatusChange={handleStatusChange}
                  onView={setDetailsTarget}
                  onAnalyze={goAnalyze}
                  onCopyLink={handleCopyLink}
                  onDelete={setDeleteTarget}
                />
              </div>
              <div className="grid gap-3 md:hidden">
                {applications.map((a) => (
                  <ApplicationCard
                    key={a.id}
                    application={a}
                    onView={setDetailsTarget}
                    onAnalyze={goAnalyze}
                    onCopyLink={handleCopyLink}
                    onDelete={setDeleteTarget}
                  />
                ))}
              </div>

              {totalPages > 1 && (
                <Pagination className="justify-end">
                  <PaginationContent>
                    <PaginationItem>
                      <PaginationPrevious
                        onClick={() => setPage(Math.max(1, page - 1))}
                        className={page <= 1 ? "pointer-events-none opacity-50" : "cursor-pointer"}
                      />
                    </PaginationItem>
                    <PaginationItem>
                      <span className="px-3 text-xs text-muted-foreground">Page {page} of {totalPages}</span>
                    </PaginationItem>
                    <PaginationItem>
                      <PaginationNext
                        onClick={() => setPage(Math.min(totalPages, page + 1))}
                        className={page >= totalPages ? "pointer-events-none opacity-50" : "cursor-pointer"}
                      />
                    </PaginationItem>
                  </PaginationContent>
                </Pagination>
              )}
            </>
          )}
        </>
      )}

      <ApplicationDetailsDialog
        open={!!detailsTarget}
        application={detailsTarget}
        onOpenChange={(open) => !open && setDetailsTarget(null)}
        onUpdate={handleUpdate}
        onStatusChange={handleStatusChange}
        onAnalyze={goAnalyze}
      />

      <Dialog open={!!deleteTarget} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete application?</DialogTitle>
            <DialogDescription>
              "{deleteTarget?.job_title}" at "{deleteTarget?.company_name}" will be permanently removed from your tracker.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteTarget(null)} className="cursor-pointer">Cancel</Button>
            <Button variant="destructive" onClick={handleConfirmDelete} className="cursor-pointer">Delete</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function TableSkeleton() {
  return (
    <div className="rounded-lg border border-border bg-card divide-y divide-border/40">
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 p-4">
          <div className="flex-1 space-y-2">
            <Skeleton className="h-3.5 w-1/3" />
            <Skeleton className="h-3 w-1/4" />
          </div>
          <Skeleton className="h-8 w-40 rounded-md" />
          <Skeleton className="h-8 w-8 rounded-md" />
        </div>
      ))}
    </div>
  )
}

export default Applications
