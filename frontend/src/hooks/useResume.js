// Hook that manages the current user's resume list: fetching, searching,
// and the mutating actions (activate / rename / delete). Upload lives in the
// upload flow; this hook is consumed by the dashboard/list.
import { useState, useEffect, useCallback, useRef } from "react"
import { resumeService } from "@/services/resumeService"

/**
 * Fetch and track a single resume by id. The async fetch is defined inside the
 * effect so its state updates sit behind an await boundary (no cascading
 * renders / synchronous setState in effect).
 */
export function useResumeResource(id) {
  const [resume, setResume] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    const run = async () => {
      try {
        const data = await resumeService.get(id)
        if (!cancelled) {
          setResume(data)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(err.message || "Failed to load resume.")
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    run()
    return () => {
      cancelled = true
    }
  }, [id, reloadKey])

  // Silent refetch (keeps current data on screen while updating).
  const reload = useCallback(() => setReloadKey((k) => k + 1), [])

  // Refetch showing the loading state again (used by the error Retry button).
  const retry = useCallback(() => {
    setLoading(true)
    setError(null)
    setReloadKey((k) => k + 1)
  }, [])

  return { resume, loading, error, reload, retry }
}

export function useResumeList(initialSearch = "") {
  const [resumes, setResumes] = useState([])
  const [activeResumeId, setActiveResumeId] = useState(null)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [search, setSearch] = useState(initialSearch)

  // Track the latest request so a slow response can't overwrite a newer one.
  const requestIdRef = useRef(0)

  const fetchResumes = useCallback(async (searchTerm) => {
    const requestId = ++requestIdRef.current
    setLoading(true)
    setError(null)
    try {
      const data = await resumeService.list(searchTerm)
      if (requestId !== requestIdRef.current) return
      setResumes(data.resumes || [])
      setActiveResumeId(data.active_resume_id ?? null)
      setTotal(data.total ?? 0)
    } catch (err) {
      if (requestId !== requestIdRef.current) return
      setError(err.message || "Failed to load resumes.")
    } finally {
      if (requestId === requestIdRef.current) setLoading(false)
    }
  }, [])

  // Debounce search input so we don't fire a request on every keystroke.
  useEffect(() => {
    const handle = setTimeout(() => fetchResumes(search), 300)
    return () => clearTimeout(handle)
  }, [search, fetchResumes])

  const refresh = useCallback(() => fetchResumes(search), [fetchResumes, search])

  const setActive = useCallback(async (id) => {
    await resumeService.setActive(id)
    await fetchResumes(search)
  }, [fetchResumes, search])

  const remove = useCallback(async (id) => {
    await resumeService.remove(id)
    await fetchResumes(search)
  }, [fetchResumes, search])

  const rename = useCallback(async (id, name) => {
    await resumeService.rename(id, name)
    await fetchResumes(search)
  }, [fetchResumes, search])

  return {
    resumes,
    activeResumeId,
    total,
    loading,
    error,
    search,
    setSearch,
    refresh,
    setActive,
    remove,
    rename,
  }
}

export default useResumeList
