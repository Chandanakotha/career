// Hooks for the ATS Results page (Stage 7): load the latest scored report and
// history for the selected resume, generate a fresh report, and view previous
// reports. Every effect state update sits behind an `await` boundary to match
// the project's lint rules and avoid cascading renders.
import { useState, useCallback, useEffect, useRef } from "react"
import { atsService } from "@/services/atsService"

export function useATSResults(resumeId) {
  const [report, setReport] = useState(null)     // currently displayed report
  const [history, setHistory] = useState([])     // list of past report summaries
  const [loading, setLoading] = useState(false)  // initial load of latest report
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState(null)

  // Track the latest request so a slow response can't overwrite a newer one.
  const requestIdRef = useRef(0)

  // Load the latest scored report + history whenever the resume changes.
  // A 404 on the report simply means "not scored yet" — not an error.
  useEffect(() => {
    if (!resumeId) return
    const requestId = ++requestIdRef.current
    let cancelled = false
    const run = async () => {
      const isCurrent = () => !cancelled && requestId === requestIdRef.current
      setLoading(true)
      try {
        const [reportResult, historyResult] = await Promise.allSettled([
          atsService.getReport(resumeId),
          atsService.getHistory(resumeId),
        ])
        if (!isCurrent()) return

        if (reportResult.status === "fulfilled") {
          setReport(reportResult.value)
          setError(null)
        } else {
          setReport(null)
          setError(reportResult.reason?.status !== 404
            ? reportResult.reason?.message || "Failed to load the report."
            : null)
        }
        setHistory(historyResult.status === "fulfilled" ? historyResult.value.reports || [] : [])
      } finally {
        if (isCurrent()) setLoading(false)
      }
    }
    run()
    return () => {
      cancelled = true
    }
  }, [resumeId])

  const generate = useCallback(async ({ force = false } = {}) => {
    if (!resumeId) return
    const requestId = ++requestIdRef.current
    setGenerating(true)
    setError(null)
    try {
      const data = await atsService.score({ resumeId, force })
      if (requestId !== requestIdRef.current) return data
      setReport(data)
      // Refresh history so a newly created report shows up.
      try {
        const h = await atsService.getHistory(resumeId)
        if (requestId === requestIdRef.current) setHistory(h.reports || [])
      } catch {
        // history refresh is best-effort
      }
      return data
    } catch (err) {
      if (requestId === requestIdRef.current) {
        setError(err.message || "Failed to generate the ATS report.")
      }
      throw err
    } finally {
      if (requestId === requestIdRef.current) setGenerating(false)
    }
  }, [resumeId])

  // Load a specific historical report into view.
  const viewReport = useCallback(async (reportId) => {
    const data = await atsService.getHistoryReport(reportId)
    setReport(data)
    return data
  }, [])

  return { report, history, loading, generating, error, generate, viewReport }
}

export default useATSResults
