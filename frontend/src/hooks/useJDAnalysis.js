// Hook for the single-JD analysis page: loads the analysis and manages the
// Mark-as-Applied toggle. Effect state updates sit behind an `await` boundary.
import { useState, useEffect, useCallback, useRef } from "react"
import { jobService } from "@/services/jobService"

export function useJDAnalysis(jdId) {
  const [analysis, setAnalysis] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [applying, setApplying] = useState(false)
  const requestIdRef = useRef(0)

  useEffect(() => {
    if (!jdId) return
    const requestId = ++requestIdRef.current
    let cancelled = false
    const run = async () => {
      const isCurrent = () => !cancelled && requestId === requestIdRef.current
      setLoading(true)
      setError(null)
      try {
        const data = await jobService.analysis(jdId)
        if (isCurrent()) setAnalysis(data)
      } catch (err) {
        if (isCurrent()) setError(err.message || "Failed to load the analysis.")
      } finally {
        if (isCurrent()) setLoading(false)
      }
    }
    run()
    return () => { cancelled = true }
  }, [jdId])

  const toggleApplied = useCallback(async (nextApplied) => {
    setApplying(true)
    try {
      if (nextApplied) await jobService.apply(jdId)
      else await jobService.unapply(jdId)
      setAnalysis((prev) => (prev ? { ...prev, applied: nextApplied } : prev))
    } finally {
      setApplying(false)
    }
  }, [jdId])

  return { analysis, loading, error, applying, toggleApplied }
}

export default useJDAnalysis
