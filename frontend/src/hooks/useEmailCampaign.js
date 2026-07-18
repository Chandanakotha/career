// Hook for the Email Campaign page: loads campaign status (progress + scheduler +
// template flags) and history/logs. Effect state updates sit behind an await
// boundary.
import { useState, useEffect, useCallback, useRef } from "react"
import { emailService } from "@/services/emailService"

export function useEmailCampaign() {
  const [status, setStatus] = useState(null)
  const [template, setTemplate] = useState(null)
  const [history, setHistory] = useState([])
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const requestIdRef = useRef(0)

  const load = useCallback(async () => {
    const requestId = ++requestIdRef.current
    setError(null)
    try {
      const [s, t, h, l] = await Promise.all([
        emailService.status(),
        emailService.getTemplate(),
        emailService.history(),
        emailService.logs(),
      ])
      if (requestId !== requestIdRef.current) return
      setStatus(s)
      setTemplate(t?.exists ? t : null)
      setHistory(h.campaigns || [])
      setLogs(l.logs || [])
    } catch (err) {
      if (requestId === requestIdRef.current) setError(err.message || "Failed to load campaign data.")
    } finally {
      if (requestId === requestIdRef.current) setLoading(false)
    }
  }, [])

  useEffect(() => {
    const run = async () => { await load() }
    run()
  }, [load])

  return { status, template, history, logs, loading, error, refresh: load }
}

export default useEmailCampaign
