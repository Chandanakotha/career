// Hook for the Application Tracker: server-side search / filter / sort /
// pagination plus the summary. Effect state updates sit behind an await boundary.
import { useState, useEffect, useCallback, useRef } from "react"
import { applicationService } from "@/services/applicationService"

const EMPTY_SUMMARY = {
  total: 0, waiting: 0, interviews: 0, offers: 0, selected: 0, rejected: 0, response_rate: 0,
}

export function useApplications() {
  const [applications, setApplications] = useState([])
  const [summary, setSummary] = useState(EMPTY_SUMMARY)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [search, setSearch] = useState("")
  const [status, setStatus] = useState("All")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [sort, setSort] = useState("newest")
  const [page, setPage] = useState(1)
  const pageSize = 10

  const requestIdRef = useRef(0)

  const fetchApps = useCallback(async (params) => {
    const requestId = ++requestIdRef.current
    setLoading(true)
    setError(null)
    try {
      const data = await applicationService.list(params)
      if (requestId !== requestIdRef.current) return
      setApplications(data.applications || [])
      setSummary(data.summary || EMPTY_SUMMARY)
      setTotal(data.total ?? 0)
    } catch (err) {
      if (requestId !== requestIdRef.current) return
      setError(err.message || "Failed to load applications.")
    } finally {
      if (requestId === requestIdRef.current) setLoading(false)
    }
  }, [])

  useEffect(() => {
    const params = { search, status, dateFrom, dateTo, sort, page, pageSize }
    const handle = setTimeout(() => fetchApps(params), 250)
    return () => clearTimeout(handle)
  }, [search, status, dateFrom, dateTo, sort, page, fetchApps])

  const refresh = useCallback(
    () => fetchApps({ search, status, dateFrom, dateTo, sort, page, pageSize }),
    [fetchApps, search, status, dateFrom, dateTo, sort, page]
  )

  // Reset to page 1 when a query dimension changes.
  const wrap = (setter) => (v) => { setPage(1); setter(v) }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return {
    applications, summary, total, totalPages,
    loading, error,
    search, status, dateFrom, dateTo, sort, page,
    setSearch: wrap(setSearch), setStatus: wrap(setStatus),
    setDateFrom: wrap(setDateFrom), setDateTo: wrap(setDateTo),
    setSort: wrap(setSort), setPage,
    refresh,
  }
}

export default useApplications
