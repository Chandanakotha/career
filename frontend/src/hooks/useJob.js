// Hook driving the JD Match Results page: server-side search / sort / filter /
// pagination plus the summary and match action. All effect state updates sit
// behind an `await` boundary to match the project's lint rules.
import { useState, useEffect, useCallback, useRef } from "react"
import { jobService } from "@/services/jobService"

const EMPTY_SUMMARY = {
  total_jds: 0, matched_count: 0, highest: null, lowest: null,
  average: null, recommended_count: 0, not_recommended_count: 0,
}

export function useJobList() {
  const [jobs, setJobs] = useState([])
  const [summary, setSummary] = useState(EMPTY_SUMMARY)
  const [total, setTotal] = useState(0)
  const [hasActiveResume, setHasActiveResume] = useState(true)
  const [activeResumeName, setActiveResumeName] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [search, setSearch] = useState("")
  const [sort, setSort] = useState("newest")
  const [filter, setFilter] = useState("all")
  const [page, setPage] = useState(1)
  const pageSize = 10

  const requestIdRef = useRef(0)

  const fetchJobs = useCallback(async (params) => {
    const requestId = ++requestIdRef.current
    setLoading(true)
    setError(null)
    try {
      const data = await jobService.list(params)
      if (requestId !== requestIdRef.current) return
      setJobs(data.jobs || [])
      setSummary(data.summary || EMPTY_SUMMARY)
      setTotal(data.total ?? 0)
      setHasActiveResume(!!data.has_active_resume)
      setActiveResumeName(data.active_resume_name || null)
    } catch (err) {
      if (requestId !== requestIdRef.current) return
      setError(err.message || "Failed to load job descriptions.")
    } finally {
      if (requestId === requestIdRef.current) setLoading(false)
    }
  }, [])

  // Debounce search; refetch whenever any query parameter changes.
  useEffect(() => {
    const handle = setTimeout(() => {
      fetchJobs({ search, sort, filter, page, pageSize })
    }, 250)
    return () => clearTimeout(handle)
  }, [search, sort, filter, page, fetchJobs])

  const refresh = useCallback(
    () => fetchJobs({ search, sort, filter, page, pageSize }),
    [fetchJobs, search, sort, filter, page]
  )

  const remove = useCallback(async (id) => {
    await jobService.remove(id)
    await fetchJobs({ search, sort, filter, page, pageSize })
  }, [fetchJobs, search, sort, filter, page])

  // Reset to page 1 whenever a filter/search/sort changes.
  const updateSearch = useCallback((v) => { setPage(1); setSearch(v) }, [])
  const updateSort = useCallback((v) => { setPage(1); setSort(v) }, [])
  const updateFilter = useCallback((v) => { setPage(1); setFilter(v) }, [])

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return {
    jobs, summary, total, totalPages, pageSize,
    hasActiveResume, activeResumeName,
    loading, error,
    search, sort, filter, page,
    setSearch: updateSearch, setSort: updateSort, setFilter: updateFilter, setPage,
    refresh, remove,
  }
}

export default useJobList
