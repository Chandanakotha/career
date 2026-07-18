// Hook for the Contact Management page: server-side search / filter / sort /
// pagination + summary + row selection for bulk actions.
import { useState, useEffect, useCallback, useRef } from "react"
import { contactService } from "@/services/contactService"

const EMPTY_SUMMARY = { total: 0, not_mailed: 0, mailed: 0, failed: 0, invalid_email: 0 }

export function useContacts() {
  const [contacts, setContacts] = useState([])
  const [summary, setSummary] = useState(EMPTY_SUMMARY)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selected, setSelected] = useState(() => new Set())

  const [search, setSearch] = useState("")
  const [status, setStatus] = useState("All")
  const [sort, setSort] = useState("newest")
  const [page, setPage] = useState(1)
  const pageSize = 10

  const requestIdRef = useRef(0)

  const fetchContacts = useCallback(async (params) => {
    const requestId = ++requestIdRef.current
    setLoading(true)
    setError(null)
    try {
      const data = await contactService.list(params)
      if (requestId !== requestIdRef.current) return
      setContacts(data.contacts || [])
      setSummary(data.summary || EMPTY_SUMMARY)
      setTotal(data.total ?? 0)
    } catch (err) {
      if (requestId !== requestIdRef.current) return
      setError(err.message || "Failed to load contacts.")
    } finally {
      if (requestId === requestIdRef.current) setLoading(false)
    }
  }, [])

  useEffect(() => {
    const params = { search, status, sort, page, pageSize }
    const handle = setTimeout(() => fetchContacts(params), 250)
    return () => clearTimeout(handle)
  }, [search, status, sort, page, fetchContacts])

  const refresh = useCallback(
    () => fetchContacts({ search, status, sort, page, pageSize }),
    [fetchContacts, search, status, sort, page]
  )

  const wrap = (setter) => (v) => { setPage(1); setter(v) }

  // Selection helpers
  const toggleSelect = useCallback((id) => {
    setSelected((prev) => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }, [])
  const toggleSelectAll = useCallback((ids, checked) => {
    setSelected((prev) => {
      const next = new Set(prev)
      ids.forEach((id) => (checked ? next.add(id) : next.delete(id)))
      return next
    })
  }, [])
  const clearSelection = useCallback(() => setSelected(new Set()), [])

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return {
    contacts, summary, total, totalPages,
    loading, error,
    search, status, sort, page,
    setSearch: wrap(setSearch), setStatus: wrap(setStatus), setSort: wrap(setSort), setPage,
    refresh,
    selected, toggleSelect, toggleSelectAll, clearSelection,
  }
}

export default useContacts
