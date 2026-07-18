import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { Plus, Search, ScanLine, Loader2, AlertTriangle } from "lucide-react"
import PageHeader from "@/components/common/PageHeader"
import EmptyState from "@/components/common/EmptyState"
import ErrorState from "@/components/common/ErrorState"
import { Button } from "@/components/ui/Button"
import { Input } from "@/components/ui/Input"
import { Skeleton } from "@/components/ui/Skeleton"
import {
  Pagination, PaginationContent, PaginationItem, PaginationPrevious, PaginationNext,
} from "@/components/ui/Pagination"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from "@/components/ui/Dialog"
import { toast } from "@/components/ui/Toast"
import { useJobList } from "@/hooks/useJob"
import { jobService } from "@/services/jobService"
import JobSummaryCards from "@/components/jd/JobSummaryCards"
import JobFilterPanel from "@/components/jd/JobFilterPanel"
import JDTable from "@/components/jd/JDTable"

export const JDMatching = () => {
  const navigate = useNavigate()
  const {
    jobs, summary, total, totalPages, hasActiveResume, activeResumeName,
    loading, error, search, sort, filter, page,
    setSearch, setSort, setFilter, setPage, refresh, remove,
  } = useJobList()

  const [matching, setMatching] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const handleMatch = async () => {
    setMatching(true)
    try {
      const res = await jobService.match()
      toast.success(res.message || "Matching complete.")
      await refresh()
    } catch (err) {
      toast.error(err.message || "Matching failed.")
    } finally {
      setMatching(false)
    }
  }

  const handleConfirmDelete = async () => {
    const target = deleteTarget
    setDeleteTarget(null)
    try {
      await remove(target.id)
      toast.success("Job description deleted.")
    } catch (err) {
      toast.error(err.message || "Failed to delete job description.")
    }
  }

  const isFiltering = search.trim() || filter !== "all"
  const showEmpty = !loading && !error && total === 0 && !isFiltering

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="JD Matching"
        description="Compare your active resume against multiple job descriptions."
        items={[{ label: "Dashboard", path: "/dashboard" }, { label: "JD Matching" }]}
      >
        <Button variant="outline" size="sm" onClick={handleMatch} disabled={matching} className="cursor-pointer">
          {matching ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ScanLine className="h-3.5 w-3.5" />}
          Run Matching
        </Button>
        <Button size="sm" onClick={() => navigate("/jd-matching/upload")} className="cursor-pointer">
          <Plus className="h-3.5 w-3.5" /> Add JD
        </Button>
      </PageHeader>

      {/* Active resume notice */}
      {!hasActiveResume ? (
        <div className="flex items-center gap-2 rounded-lg border border-warning/30 bg-warning/10 p-3 text-xs text-warning">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          No active resume found. Set an active resume before matching job descriptions.
        </div>
      ) : (
        <p className="text-xs text-muted-foreground/70">
          Matching against active resume: <span className="font-semibold text-foreground">{activeResumeName}</span>
        </p>
      )}

      <JobSummaryCards summary={summary} />

      {error ? (
        <ErrorState title="Couldn't load job descriptions" message={error} onRetry={refresh} />
      ) : showEmpty ? (
        <EmptyState
          title="No Job Descriptions Yet"
          description="Add job descriptions to compare them against your active resume."
          type="default"
          actionText="Add Job Description"
          onAction={() => navigate("/jd-matching/upload")}
        />
      ) : (
        <>
          {/* Search + filters */}
          <div className="space-y-3">
            <div className="relative max-w-sm">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground/60" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search company, title or keyword…"
                className="pl-9"
                aria-label="Search job descriptions"
              />
            </div>
            <JobFilterPanel filter={filter} onFilterChange={setFilter} sort={sort} onSortChange={setSort} />
          </div>

          {loading ? (
            <JDTableSkeleton />
          ) : jobs.length === 0 ? (
            <EmptyState
              title="No Matching Results"
              description="No job descriptions match your search or filter. Try adjusting them."
              type="default"
            />
          ) : (
            <>
              <p className="text-xs text-muted-foreground">
                {total} job description{total === 1 ? "" : "s"}
              </p>
              <JDTable
                jobs={jobs}
                onView={(job) => navigate(`/jd-matching/${job.id}`)}
                onDelete={setDeleteTarget}
              />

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

      <Dialog open={!!deleteTarget} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete job description?</DialogTitle>
            <DialogDescription>
              "{deleteTarget?.job_title}" at "{deleteTarget?.company_name}" and its match will be permanently removed.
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

function JDTableSkeleton() {
  return (
    <div className="rounded-lg border border-border bg-card divide-y divide-border/40">
      {Array.from({ length: 5 }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 p-4">
          <Skeleton className="h-9 w-9 rounded-lg" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-3.5 w-1/3" />
            <Skeleton className="h-3 w-1/4" />
          </div>
          <Skeleton className="h-6 w-24 rounded-full" />
          <Skeleton className="h-8 w-8 rounded-md" />
        </div>
      ))}
    </div>
  )
}

export default JDMatching
